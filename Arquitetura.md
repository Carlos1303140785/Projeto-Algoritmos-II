```
Projeto-Algoritmos-II-main/
├── docs/                      # Documentação
│   ├── diagramas/             # DER, diagrama de classes, modelo relacional
│   └── protótipo/             # Protótipo desenvolvido no penpot
├── data/
│   └── script.sql             # Cópia do script SQL na raiz do projeto
├── src/
│   └── organizador/
│       ├── api/               # Integração com serviços externos
│       │   └── tmdb_service.py    # Conexão e buscas na API do TMDB
│       ├── data/              # Banco de dados e script SQL
│       │   ├── database.py        # Conexão SQLite e queries (mídias, gêneros, arquivos, último reproduzido)
│       │   └── script.sql         # Script SQLite (Midia, Filme, Serie, Genero, Diretorio, Possuir, Conter, Arquivo, Progresso)
│       ├── entity/            # Modelos de entidade (Arquivo, Lista, ItemLista, Usuario)
│       ├── managers/          # Regras de negócio
│       │   ├── gerenciador_arquivo.py
│       │   ├── gerenciador_listas.py
│       │   └── media_selector.py  # Vincula vídeos às mídias e decide o que pode ser reproduzido
│       ├── presenters/        # Lógica de apresentação (MVP)
│       │   └── main_presenter.py  # Conecta a View com a Data, a API e o media_selector
│       ├── views/             # Interfaces gráficas (PySide6)
│       │   └── main_window.py     # Janela principal baseada no protótipo do Penpot
│       ├── paths.py           # Utilitário para achar caminhos de arquivos/pastas
│       └── main.py            # Ponto de entrada da aplicação
├── Normas.md                  # Convenções de nomes
├── Requisitos_Prioridade_Complexidade.ods
├── requirements.txt           # Dependências (PySide6, requests)
└── README.md
```

**Camadas e responsabilidades (MVP)**

- View (main_window.py): só desenha a tela e faz os diálogos do Qt. Avisa o presenter por sinais (playMediaRequested, chooseMediaRequested, etc.) e expõe métodos como ask_video_files, ask_choose_file e play_file.
- Presenter (main_presenter.py): decide o que fazer a cada ação do usuário. Não importa Qt, então pode ser testado com uma view falsa.
- Managers (media_selector.py): regras de negócio. Valida os arquivos de vídeo, vincula à mídia e lista os que existem no disco.
- Data (database.py): único ponto de acesso ao SQLite.
- API (tmdb_service.py): único ponto de acesso ao TMDB.

**Fluxo de reprodução**

1. O usuário clica em play (card ou tela de detalhes). A view emite playMediaRequested(media).
2. O presenter pergunta ao media_selector pelo último arquivo reproduzido (tabela Progresso). Se ele ainda existir no disco, abre direto.
3. Sem histórico (ou se o arquivo sumiu), o presenter segue o fluxo de escolha:
   - nenhum arquivo vinculado: a view abre o explorador (seleção múltipla) e o media_selector valida e vincula cada vídeo (tabela Arquivo);
   - filme com um só arquivo: reproduz direto;
   - série, ou vários arquivos: a view lista os arquivos, com o episódio seguinte ao último pré-selecionado e a opção de vincular mais.
4. A view abre o arquivo no player padrão (QDesktopServices) e, se deu certo, o presenter registra o arquivo como último reproduzido.

O botão ☰ da tela de detalhes (chooseMediaRequested) executa só o passo de escolha, para trocar de episódio.
