/**
 * V5 LIVE GAME SDK — Protocolo Unificado de Eventos para Jogos de Transmissão 9:16
 * Holding V5 Apollo — Divisão de Transmissão & Jogos
 * Versão: 2.0.0 (Auto-detecção de Ambiente: OBS vs Test Lab vs Standalone)
 */

(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define([], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.V5LiveSDK = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {

  class V5LiveGameSDK {
    constructor(options = {}) {
      this.gameId = options.gameId || 'v5_game';
      this.autoBotEnabled = options.autoBotEnabled !== undefined ? options.autoBotEnabled : true;
      this.autoBotInterval = options.autoBotInterval || 2500;
      this.autoBotSilenceThreshold = options.autoBotSilenceThreshold || 3000;
      
      // Auto-detecção de Ambiente de Execução
      this.env = this.detectEnvironment();
      this.isOBS = this.env === 'obs';
      this.isIframe = this.env === 'test_lab';
      this.isStandalone = this.env === 'standalone';

      // Parâmetros de customização injetados via URL pelo Cockpit do Streamer
      this.config = this.parseUrlConfig();

      this.callbacks = {
        comment: [],
        gift: [],
        like: [],
        round_start: [],
        round_end: [],
        telemetry: [],
        any: []
      };

      this.channel = null;
      this.botTimer = null;
      this.telemetryAnimId = null;
      this.lastEventTime = Date.now();
      this.seenEventIds = new Set();
      this.seenEventList = [];

      // Métricas de Telemetria e Desempenho (Etapa 004)
      this.telemetryEnabled = options.telemetryEnabled !== undefined ? options.telemetryEnabled : true;
      this.telemetryStats = {
        fps: 60,
        frameTimeMs: 16.6,
        frameDrops: 0,
        memoryMB: 0,
        isHealthy: true
      };

      this.initBroadcastChannel();
      this.initWindowListener();
      this.ws = null;
      this.wsReconnectAttempts = 0;
      this.initWebSocketBridge();

      if (this.autoBotEnabled) {
        this.initAutoBot();
      }

      if (this.telemetryEnabled) {
        this.initTelemetry();
      }

      // Notifica o ambiente sobre prontidão
      this.notifyReady();
    }

    /**
     * Auto-detecta se o jogo está rodando no OBS Studio,
     * dentro do Test Lab (Iframe) ou como aba Standalone no navegador.
     */
    parseUrlConfig() {
      try {
        const params = new URLSearchParams(window.location.search);
        return {
          streamer: params.get('streamer') || 'streamer_v5',
          token: params.get('token') || null,
          teamA: params.get('teamA') || null,
          teamB: params.get('teamB') || null,
          cmdA: params.get('cmdA') || null,
          cmdB: params.get('cmdB') || null,
          goal: params.get('goal') ? parseInt(params.get('goal'), 10) : null,
          giftMul: params.get('giftMul') ? parseFloat(params.get('giftMul')) : 10,
          theme: params.get('theme') || 'neon',
          ws: params.get('ws') === '1' || params.get('ws') === 'true',
          wsHost: params.get('wsHost') || 'localhost:3014'
        };
      } catch (e) {
        return { streamer: 'streamer_v5', giftMul: 10 };
      }
    }

    getConfig() {
      return this.config;
    }

    initWebSocketBridge() {
      const shouldConnect = this.config.ws || window.location.search.includes('ws=1');
      if (!shouldConnect) return;

      const wsHost = this.config.wsHost || 'localhost:3014';
      const streamer = this.config.streamer || 'streamer_v5';
      const protocol = (window.location.protocol === 'https:' || wsHost.includes('.v5apollo.com')) ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${wsHost}/ws/live/${encodeURIComponent(streamer)}`;

      try {
        console.log(`[V5LiveSDK] Conectando ao WebSocket Live Bridge: ${wsUrl}`);
        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
          console.log('[V5LiveSDK] 🟢 Conectado ao WebSocket Live Bridge!');
          this.wsReconnectAttempts = 0;
          window.dispatchEvent(new CustomEvent('v5_bridge_status', { detail: { connected: true, wsUrl } }));
        };

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'BRIDGE_CONNECTED' || data.type === 'PONG') return;
            window.postMessage(data, '*');
            this.dispatch(data);
          } catch (err) {
            console.warn('[V5LiveSDK] Erro ao processar mensagem do bridge:', err);
          }
        };

        this.ws.onclose = () => {
          this.ws = null;
          window.dispatchEvent(new CustomEvent('v5_bridge_status', { detail: { connected: false } }));
          const delay = Math.min(10000, 1500 * Math.pow(1.5, this.wsReconnectAttempts++));
          setTimeout(() => this.initWebSocketBridge(), delay);
        };

        this.ws.onerror = (err) => {
          console.warn('[V5LiveSDK] Erro na conexão do WebSocket Bridge:', err);
        };
      } catch (e) {
        console.warn('[V5LiveSDK] WebSocket indisponível:', e);
      }
    }

    detectEnvironment() {
      // 1. OBS Browser Source
      const isOBS = (
        typeof window.obsstudio !== 'undefined' ||
        window.location.search.includes('obs=1') ||
        (navigator.userAgent && navigator.userAgent.toLowerCase().includes('obs'))
      );
      if (isOBS) return 'obs';

      // 2. Test Lab Iframe
      const isIframe = window.self !== window.top || window.location.search.includes('testlab=1');
      if (isIframe) return 'test_lab';

      // 3. Standalone Browser
      return 'standalone';
    }

    notifyReady() {
      const readyPayload = {
        type: 'SDK_READY',
        gameId: this.gameId,
        env: this.env,
        timestamp: Date.now()
      };

      // Notifica o Test Lab se estiver em iframe
      if (this.isIframe && window.parent) {
        window.parent.postMessage(readyPayload, '*');
      }

      // Notifica via BroadcastChannel
      if (this.channel) {
        try {
          this.channel.postMessage(readyPayload);
        } catch (e) {}
      }

      // Emite evento DOM local
      window.dispatchEvent(new CustomEvent('v5_sdk_ready', { detail: readyPayload }));
    }

    initBroadcastChannel() {
      try {
        if (typeof BroadcastChannel !== 'undefined') {
          this.channel = new BroadcastChannel('v5_broadcaster_games');
          this.channel.onmessage = (event) => {
            if (event.data && event.data.type !== 'SDK_READY') {
              this.dispatch(event.data);
            }
          };
        }
      } catch (err) {
        console.warn('[V5LiveSDK] BroadcastChannel indisponível:', err);
      }
    }

    initWindowListener() {
      // Escuta CustomEvent da janela
      window.addEventListener('v5_event', (event) => {
        if (event.detail) {
          this.dispatch(event.detail);
        }
      });

      // Escuta postMessage (Iframe Test Lab ou Broadcaster Cockpit)
      window.addEventListener('message', (event) => {
        if (event.data && (event.data.type || event.data.action || event.data.comment)) {
          if (event.data.type === 'SDK_READY') return;
          this.dispatch(event.data);
        }
      });
    }

    /**
     * Normalizador padronizado de payloads de eventos de live
     */
    normalizePayload(raw) {
      if (!raw) return null;

      let type = raw.type || 'comment';
      const comment = (raw.comment || raw.action || '').toString().trim();
      const giftName = raw.giftName || null;
      let weight = Number(raw.weight) || Number(raw.coins) || 1;
      let team = raw.team || null;

      // Normalização de Time (1 -> A, 2 -> B, 3 -> C)
      if (!team) {
        const lower = comment.toLowerCase();
        if (comment === '1' || lower.includes('azul') || lower.includes('blue')) team = 'A';
        else if (comment === '2' || lower.includes('vermelho') || lower.includes('red') || lower.includes('laranja')) team = 'B';
        else if (comment === '3' || lower.includes('ouro') || lower.includes('jackpot') || lower.includes('gold')) team = 'C';
      }

      // Se possui nome de presente, forçar type = gift
      if (giftName || raw.coins) {
        type = 'gift';
      } else if (raw.type === 'like' || raw.action === 'tap') {
        type = 'like';
      }

      return {
        id: raw.id || raw.eventId || raw.msgId || null,
        type: type,
        action: raw.action || (type === 'gift' ? 'boost' : (type === 'like' ? 'tap' : 'vote')),
        comment: comment,
        team: team,
        user: raw.user || '@espectador',
        giftName: giftName,
        coins: Number(raw.coins) || (type === 'gift' ? weight : 0),
        weight: weight,
        count: Number(raw.count) || 1,
        isBot: Boolean(raw.isBot),
        isManual: Boolean(raw.isManual),
        timestamp: raw.timestamp || Date.now()
      };
    }

    dispatch(rawData) {
      const data = this.normalizePayload(rawData);
      if (!data) return;

      // Desduplicação LRU (previne duplo processamento em bridges redundantes)
      if (data.id) {
        if (this.seenEventIds.has(data.id)) return;
        this.seenEventIds.add(data.id);
        this.seenEventList.push(data.id);
        if (this.seenEventList.length > 200) {
          this.seenEventIds.delete(this.seenEventList.shift());
        }
      }

      this.lastEventTime = Date.now();

      if (this.callbacks[data.type]) {
        this.callbacks[data.type].forEach(fn => fn(data));
      }
      this.callbacks.any.forEach(fn => fn(data));
    }

    /**
     * Motor Anti-Silêncio Universal Embutido (Etapa 009)
     * Injeção determinística de microações após 2.5s de inatividade com balanceamento elástico.
     */
    initAutoBot() {
      const mockUsers = [
        '@carlos_gamer', '@mari_tiktok', '@lucas_stream', '@renata_pro',
        '@thiago_live', '@ana_clara99', '@bruno_sp', '@danilo_play',
        '@julia_v5', '@pedro_fps', '@camila_br', '@felipe_yt'
      ];
      
      const mockGifts = [
        { name: 'Rosa Virtual', coins: 1, weight: 5 },
        { name: 'Moeda V5', coins: 5, weight: 15 },
        { name: 'Coração', coins: 10, weight: 25 }
      ];

      this.scoreA = 0;
      this.scoreB = 0;

      const scheduleTick = () => {
        // Intervalo estocástico variável (1.8s a 3.0s)
        const delay = 1800 + Math.floor(Math.random() * 1200);

        this.botTimer = setTimeout(() => {
          // Se houve evento real nos últimos 2.5 segundos, não injeta bot
          if (Date.now() - this.lastEventTime < 2500) {
            scheduleTick();
            return;
          }

          // Balanceamento elástico: favorece levemente o time que está atrás
          let team = 'A';
          const diff = this.scoreA - this.scoreB;
          if (diff > 40) team = Math.random() < 0.65 ? 'B' : 'A';
          else if (diff < -40) team = Math.random() < 0.65 ? 'A' : 'B';
          else team = Math.random() < 0.5 ? 'A' : 'B';

          const isGift = Math.random() < 0.15;
          const randomUser = mockUsers[Math.floor(Math.random() * mockUsers.length)];

          if (isGift) {
            const gift = mockGifts[Math.floor(Math.random() * mockGifts.length)];
            this.dispatch({
              type: 'gift',
              action: 'boost',
              team: team,
              user: randomUser,
              giftName: gift.name,
              coins: gift.coins,
              weight: gift.weight,
              isBot: true
            });
          } else {
            this.dispatch({
              type: 'comment',
              action: 'vote',
              team: team,
              user: randomUser,
              comment: team === 'A' ? '1' : '2',
              weight: 1,
              isBot: true
            });
          }

          scheduleTick();
        }, delay);
      };

      scheduleTick();
    }

    updateScores(scoreA, scoreB) {
      this.scoreA = scoreA;
      this.scoreB = scoreB;
    }

    /**
     * Monitor de Telemetria e Desempenho (60 FPS & CPU)
     */
    initTelemetry() {
      let lastTime = performance.now();
      let frames = 0;
      let lastFpsUpdate = lastTime;
      let totalDelta = 0;

      const telemetryLoop = (now) => {
        frames++;
        const delta = now - lastTime;
        totalDelta += delta;

        // Se delta > 33.3ms, houve frame drop abaixo de 30 FPS
        if (delta > 33.3) {
          this.telemetryStats.frameDrops++;
        }

        lastTime = now;

        // Atualização periódica de 1 em 1 segundo
        if (now - lastFpsUpdate >= 1000) {
          const fps = Math.round((frames * 1000) / (now - lastFpsUpdate));
          const avgFrameTime = Number((totalDelta / frames).toFixed(1));

          let memoryMB = 0;
          if (typeof performance !== 'undefined' && performance.memory) {
            memoryMB = Number((performance.memory.usedJSHeapSize / (1024 * 1024)).toFixed(1));
          }

          this.telemetryStats.fps = Math.min(60, fps);
          this.telemetryStats.frameTimeMs = avgFrameTime;
          this.telemetryStats.memoryMB = memoryMB;
          this.telemetryStats.isHealthy = fps >= 50;

          // Emite para inscritos locais
          if (this.callbacks.telemetry) {
            this.callbacks.telemetry.forEach(fn => fn(this.telemetryStats));
          }

          // Envia dados para o parent do Test Lab via postMessage
          if (this.isIframe && window.parent) {
            window.parent.postMessage({
              type: 'TELEMETRY_STATS',
              gameId: this.gameId,
              stats: this.telemetryStats
            }, '*');
          }

          frames = 0;
          totalDelta = 0;
          lastFpsUpdate = now;
        }

        this.telemetryAnimId = requestAnimationFrame(telemetryLoop);
      };

      this.telemetryAnimId = requestAnimationFrame(telemetryLoop);
    }

    onTelemetry(callback) {
      if (this.callbacks.telemetry) {
        this.callbacks.telemetry.push(callback);
      }
      return this;
    }

    getStats() {
      return { ...this.telemetryStats };
    }

    // Assinatura de Eventos
    on(type, callback) {
      if (this.callbacks[type]) {
        this.callbacks[type].push(callback);
      }
      return this;
    }

    onComment(callback) {
      return this.on('comment', callback);
    }

    onGift(callback) {
      return this.on('gift', callback);
    }

    onLike(callback) {
      return this.on('like', callback);
    }

    onAny(callback) {
      return this.on('any', callback);
    }

    /**
     * Emite eventos de volta para o ecossistema (Broadcaster / Test Lab)
     */
    emit(type, payload = {}) {
      const fullData = {
        type: type,
        gameId: this.gameId,
        env: this.env,
        ...payload,
        timestamp: Date.now()
      };

      if (this.channel) {
        try {
          this.channel.postMessage(fullData);
        } catch (e) {}
      }

      if (this.isIframe && window.parent) {
        window.parent.postMessage(fullData, '*');
      }

      window.dispatchEvent(new CustomEvent(`v5_${type}`, { detail: fullData }));
    }

    // Dispara manualmente um evento
    triggerManual(data) {
      this.dispatch({
        ...data,
        isManual: true
      });
    }

    destroy() {
      if (this.botTimer) clearInterval(this.botTimer);
      if (this.telemetryAnimId) cancelAnimationFrame(this.telemetryAnimId);
      if (this.channel) this.channel.close();
    }
  }

  return V5LiveGameSDK;
}));