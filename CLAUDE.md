# Regras do projeto
- MVP acadêmico (UFCG) que deve evoluir para produto vendável: reconhecimento facial na entrada + contagem de lotação, processamento local (fog), notebook antigo só com CPU.
- ESPECIFICACAO.md é a visão inicial do projeto, não uma regra fixa. Implemente só o que a etapa atual pedir. Quando decidirmos mudar algo, atualize a ESPECIFICACAO.md e anote a decisão em DECISOES.md (data + o que mudou + por quê).
- Código, comentários, README e interface em português do Brasil.
- Duas pessoas trabalham no projeto: antes de começar, puxe as mudanças mais recentes; ao terminar, rode os testes, faça commit com mensagem clara em português e envie.
- Nunca salvar vídeo. Câmera interna nunca salva imagem nem identidade.
- Painel sempre em tema claro, visual limpo.
- Toda mudança de comportamento precisa de teste em tests/.
- Só usar modelos e bibliotecas com licença que permita uso comercial (MIT, Apache, BSD). Modelos só-pesquisa (ex.: InsightFace) apenas como opção de comparação, nunca como padrão.

# Onde fica cada coisa
- `roteiro_mvp.md`: etapas do MVP (0 a 6) e o que define cada uma como pronta.
- `ESPECIFICACAO.md`: requisitos completos. `DECISOES.md`: mudanças em relação a ela.
- O código fica em `reconhecimento_sala/`. Rode comandos e testes de dentro dessa pasta (`cd reconhecimento_sala && python -m pytest`).
- Python 3.11. Modelos de IA só via a interface em `src/modelos/`; o resto do código nunca chama um modelo diretamente.
- Todo código usa `relogio.agora()`, nunca `datetime.now()` direto.
