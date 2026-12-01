# Reconhecimento facial e contagem de lotação

Protótipo acadêmico (Engenharia Elétrica, UFCG) que deve evoluir para produto. Uma câmera na entrada reconhece pelo rosto quem entra e registra a presença; outra câmera dentro da sala só conta quantas pessoas há. Tudo roda localmente num notebook só com CPU, sem nuvem.

> **Estado atual: Etapa 1.** Reconhecimento de rostos ao vivo na webcam, com galeria no SQLite. Veja as próximas etapas em [roteiro_mvp.md](roteiro_mvp.md).

## Documentos

- [ESPECIFICACAO.md](ESPECIFICACAO.md): visão completa e requisitos.
- [roteiro_mvp.md](roteiro_mvp.md): etapas do MVP e como trabalhar em dupla.
- [DECISOES.md](DECISOES.md): o que mudou em relação à especificação, e por quê.
- [CLAUDE.md](CLAUDE.md): regras que o Claude Code segue neste projeto.

## Instalação

Requer **Python 3.11**.

**Linux**
```bash
git clone https://github.com/hugovieiraz/Estudo-Vis-o-Computacional.git
cd Estudo-Vis-o-Computacional/reconhecimento_sala
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

**Windows (PowerShell)**
```powershell
git clone https://github.com/hugovieiraz/Estudo-Vis-o-Computacional.git
cd Estudo-Vis-o-Computacional\reconhecimento_sala
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
```

**Opcional, só para comparação na pesquisa (InsightFace, uso não comercial):**
```bash
pip install -r requirements-pesquisa.txt
```
No Windows, o `insightface` precisa do *Microsoft C++ Build Tools* (instale a carga "Desenvolvimento para desktop com C++" e rode o `pip` de novo).

## Como rodar (Etapa 1)

De dentro de `reconhecimento_sala/`, com o ambiente ativado:

```bash
python ferramentas/baixar_modelos.py   # só na primeira vez: YuNet + SFace (~39 MB) em modelos_baixados/
python main.py                         # webcam 0; tecla q fecha
python main.py --fonte video.mp4       # testar com um arquivo de vídeo
```

Cores na janela: **verde** = reconhecido (mostra o ID e a similaridade), **amarelo** = incerto (não faz nada),
**azul** = rosto novo sendo confirmado ("novo?") ou acabou de virar `desconhecido_NNN`, **cinza** = rosto pequeno demais (longe).
Um rosto só vira `desconhecido_NNN` depois de aparecer em 3 quadros analisados seguidos.
A galeria fica em `dados/banco.db`; para começar do zero, apague esse arquivo.

## Estrutura

```
reconhecimento_sala/
  config.yaml            # todos os parâmetros
  main.py                # serviço de captura e processamento
  painel.py              # painel Streamlit (tema claro)
  src/                   # captura, reconhecimento, galeria, presença, alertas, lotação, banco, relógio
  src/modelos/           # interface trocável dos modelos (YuNet+SFace, InsightFace, YOLOX)
  ferramentas/           # cadastro por fotos, calibração, dados sintéticos, gerenciamento
  tests/                 # pytest
  dados/                 # banco e fotos (criado na execução, fora do git)
```

## Trabalho em dupla com Git

1. **Baixar o projeto (só na primeira vez):** `git clone https://github.com/hugovieiraz/Estudo-Vis-o-Computacional.git`
2. **Antes de começar a trabalhar:** `git pull` para pegar o que o colega enviou.
3. **Trabalhe num branch seu:** `git checkout -b etapa-2-presenca` (um branch por etapa ou parte).
4. **Ao terminar:** rode `python -m pytest`, depois `git add .`, `git commit -m "mensagem clara em português"` e `git push -u origin <seu-branch>`.
5. **Juntar:** abra um Pull Request no GitHub; o colega revisa e faz o merge na `main`. Com o Claude Code, basta pedir "salva e envia o que eu fiz" ou "puxa o que meu amigo fez".

## Privacidade (LGPD), resumo

- A pessoa assina um termo de consentimento em papel antes de qualquer coleta.
- Só autorizados podem ser nomeados; desconhecidos não rotulados são apagados em 48 h.
- O sistema nunca salva vídeo; a câmera interna nunca salva imagem nem identidade.
