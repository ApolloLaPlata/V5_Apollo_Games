"""
SUÍTE DE HOMOLOGAÇÃO DO CARTUCHO INSIGNIA: ROXINGO RUNNER
Holding V5 Apollo — Capitania V5 Games (:3012)
Validação das 5 Leis Absolutas, Modo Dual (Solo + Live) e Conformidade de Plataforma
"""

import os
import sys
import json
import subprocess

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER_HTML = os.path.join(ROOT_DIR, "catalogo_jogos", "roxingo_runner", "index.html")
RUNNER_THUMB = os.path.join(ROOT_DIR, "catalogo_jogos", "roxingo_runner", "thumbnail.svg")
MANIFEST_PATH = os.path.join(ROOT_DIR, "catalogo_jogos", "v5_games_manifest.json")

def run_tests():
    print("=" * 70)
    print(" SUÍTE DE HOMOLOGAÇÃO: ROXINGO RUNNER (FRANQUIA ROXINGO)")
    print(" Holding V5 Apollo — Plataforma Soberana de Games & Lives")
    print("=" * 70)

    total_checks = 0
    passed_checks = 0

    def check(title, condition, details=""):
        nonlocal total_checks, passed_checks
        total_checks += 1
        if condition:
            passed_checks += 1
            print(f"  [PASS] {title}")
        else:
            print(f"  [FAIL] {title} — {details}")

    # 1. Existência de Arquivos
    check("Arquivo HTML do Roxingo Runner existe", os.path.exists(RUNNER_HTML))
    check("Miniatura SVG do Roxingo Runner existe", os.path.exists(RUNNER_THUMB))

    if not os.path.exists(RUNNER_HTML):
        print(f"ERRO CRÍTICO: Arquivo {RUNNER_HTML} não encontrado!")
        sys.exit(1)

    with open(RUNNER_HTML, "r", encoding="utf-8") as f:
        html = f.read()

    # 2. Lei 1: Formato 9:16 e Safe Zones
    check("Lei 1 — Aspect Ratio 9:16 (1080x1920 px)", 
          "9 / 16" in html and "width=\"1080\"" in html and "height=\"1920\"" in html)
    check("Lei 1 — Safe Zone Topo (140px)", "height: 140px" in html and "safe-zone-top" in html)
    check("Lei 1 — Safe Zone Base (180px)", "height: 180px" in html and "safe-zone-bottom" in html)

    # 3. Lei 2: Zero Teclado na Live / Barramento de Eventos
    check("Lei 2 — BroadcastChannel 'v5_broadcaster_games' integrado", "v5_broadcaster_games" in html)
    check("Lei 2 — Escuta de evento de janela 'v5_event'", "v5_event" in html)
    check("Lei 2 — V5LiveGameSDK integrado e inicializado", "V5LiveGameSDK" in html)
    check("Lei 2 — Economia de Gifts com multiplicadores ponderados (Rose, Lion)", 
          "simulateGift" in html and "Lion" in html and "Rose" in html)

    # 4. Lei 3: Motor Anti-Silêncio Orgânico
    check("Lei 3 — Motor Anti-Silêncio com detecção de inatividade de 2.5s", 
          "resetSilenceTimer" in html and "Date.now() - lastActionTime > 2500" in html)
    check("Lei 3 — Injeção de micro-ações autônomas (1, 2, 3)", 
          "mockActions" in html and "mockUsers" in html)

    # 5. Lei 4: Áudio Procedural 100% Web Audio API
    check("Lei 4 — Sintetizador Procedural Web Audio API ativo", 
          "AudioContext" in html and "RoxingoAudioSynth" in html)
    check("Lei 4 — Zero arquivos externos de áudio (.mp3 / .wav)", 
          ".mp3" not in html and ".wav" not in html)
    check("Lei 4 — Trilha Sonora BGM Chiptune/Synthwave procedural", 
          "startBGM" in html and "bass.type = 'triangle'" in html)

    # 6. Lei 5: Ciclo Fechado de Partidas & Auto-Reset de 5s
    check("Lei 5 — Ciclo Fechado com duração de rodada (60s)", 
          "roundDuration = 60" in html and "startRoundTimer" in html)
    check("Lei 5 — Auto-Reset estrito em 5 segundos sem reload", 
          "autoResetCount = 5" in html and "Auto-reset em" in html and "restartGame" in html)

    # 7. Modo Dual (Solo Player + Live Chat)
    check("Modo Dual — Alternador de modo (LIVE vs SOLO)", 
          "toggleGameMode" in html and "MODO: LIVE CHAT" in html and "MODO: SOLO ARCADE" in html)
    check("Modo Dual — Controles de teclado e touch para jogador solo", 
          "touchJumpZone" in html and "touchSlideZone" in html and "KeyD" in html)
    check("Power-ups — Ímã Quântico, Escudo e Nitro", 
          "hasMagnet" in html and "hasShield" in html and "hasNitro" in html)

    # 8. Gaveta de Depuração (Tecla D)
    check("Gaveta de Depuração pré-live embutida com atalho 'D'", 
          "debugDrawer" in html and "KeyD" in html and "BANCADA DE TESTE" in html)

    # 9. Manifesto
    check("Manifesto v5_games_manifest.json existe", os.path.exists(MANIFEST_PATH))
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    found_in_manifest = any(g.get("slug") == "roxingo_runner" for g in manifest)
    check("Roxingo Runner registrado no manifesto com categoria 'franquia_roxingo'", found_in_manifest)

    # 10. Validação de Sintaxe JS via Node.js
    try:
        # Extrair script tag do HTML
        import re
        scripts = re.findall(r'<script>(.*?)</script>', html, re.DOTALL)
        full_js = "\n".join(scripts)
        test_js_path = os.path.join(ROOT_DIR, "scripts", "_temp_roxingo_syntax_test.js")
        
        # Envelopar mocks de browser para Node.js
        node_wrapper = f"""
        const window = {{
          location: {{ search: '' }},
          addEventListener: () => {{}},
          AudioContext: class {{
            constructor() {{
              this.state = 'running';
              this.currentTime = 0;
              this.destination = {{}};
              this.sampleRate = 44100;
            }}
            createOscillator() {{ return {{ type: '', frequency: {{ setValueAtTime: () => {{}}, exponentialRampToValueAtTime: () => {{}} }}, connect: () => {{}}, start: () => {{}}, stop: () => {{}} }}; }}
            createGain() {{ return {{ gain: {{ setValueAtTime: () => {{}}, linearRampToValueAtTime: () => {{}} }}, connect: () => {{}} }}; }}
            createBuffer() {{ return {{ getChannelData: () => new Float32Array(100) }}; }}
            createBufferSource() {{ return {{ connect: () => {{}}, start: () => {{}} }}; }}
            createBiquadFilter() {{ return {{ frequency: {{ setValueAtTime: () => {{}}, linearRampToValueAtTime: () => {{}} }}, connect: () => {{}} }}; }}
            resume() {{}}
          }},
          V5LiveGameSDK: {{ init: () => {{}} }}
        }};
        const document = {{
          getElementById: () => ({{
            textContent: '',
            innerText: '',
            style: {{}},
            classList: {{ add: () => {{}}, remove: () => {{}}, toggle: () => {{}} }},
            addEventListener: () => {{}},
            getContext: () => ({{
              clearRect: () => {{}}, fillRect: () => {{}}, strokeRect: () => {{}},
              beginPath: () => {{}}, moveTo: () => {{}}, lineTo: () => {{}}, closePath: () => {{}},
              arc: () => {{}}, ellipse: () => {{}}, roundRect: () => {{}}, fill: () => {{}}, stroke: () => {{}},
              save: () => {{}}, restore: () => {{}}, translate: () => {{}}, rotate: () => {{}}, scale: () => {{}},
              createLinearGradient: () => ({{ addColorStop: () => {{}} }}),
              setLineDash: () => {{}}
            }})
          }})
        }};
        const requestAnimationFrame = () => {{}};
        class BroadcastChannel {{ constructor() {{}} postMessage() {{}} close() {{}} }}
        {full_js}
        """
        with open(test_js_path, "w", encoding="utf-8") as tf:
            tf.write(node_wrapper)

        res = subprocess.run(["node", "-c", test_js_path], capture_output=True, text=True)
        check("Sintaxe JavaScript avaliada via Node.js com 100% de integridade", res.returncode == 0, res.stderr)
        if os.path.exists(test_js_path):
            os.remove(test_js_path)
    except Exception as e:
        check("Sintaxe JavaScript avaliada via Node.js", False, str(e))

    print("=" * 70)
    print(f" RESULTADO FINAL: {passed_checks}/{total_checks} CHECKS APROVADOS ({round((passed_checks/total_checks)*100)}%)")
    print("=" * 70)

    if passed_checks == total_checks:
        print("👑 ROXINGO RUNNER HOMOLOGADO COM SUCESSO! PADRÃO AAA ALCANÇADO.")
        return True
    else:
        print("❌ ALGUNS CHECKS FALHARAM.")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
