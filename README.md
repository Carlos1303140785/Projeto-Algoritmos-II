**Media Shell**

  O Media Shell tem como propósito ajudar na preservação de mídias (filmes/séries) antigas que foram portadas
para o ambiente virtual, oferecendo uma forma prática de organizar e facilitar o acesso e reprodução das mesmas. 
  Isso é feito através da conexão com a API do The Movie Database que permite com que as informações dos filmes e séries sejam 
expostos automaticamente ao adicionar um filme ao programa.

**Estrutura e Organização dos Módulos**

O projeto segue uma arquitetura em camadas para separar a interface gráfica, as regras de negócio, a persistência de dados e a integração com serviços externos:

```text
Projeto-Algoritmos-II-main/
├── data/
│   └── script.sql                 # Script SQL inicial para criação das tabelas do banco
├── docs/
│   ├── diagramas/                 # Diagrama Entidade-Relacionamento, Classe e Modelo Relacional
│   └── protótipo/                 # Protótipo visual da interface (Penpot)
├── src/
│   └── organizador/
│       ├── api/
│       │   └── tmdb_service.py    # Comunicação e busca de metadados na API do TMDB
│       ├── data/
│       │   ├── database.py        # Gerenciamento de conexão e operações no banco de dados
│       │   └── script.sql         # Esquema relacional do banco de dados
│       ├── entity/
│       │   ├── arquivo.py         # Modelo de entidade representando o arquivo de mídia
│       │   ├── item_lista.py      # Modelo associativo entre mídias e listas personalizadas
│       │   ├── lista.py           # Modelo de entidade representando coleções/listas
│       │   └── usuario.py         # Modelo de entidade representando o usuário do sistema
│       ├── managers/
│       │   ├── gerenciador_arquivo.py  # Regras de negócio para cadastro, busca e manipulação de mídias
│       │   └── gerenciador_listas.py   # Regras de negócio para criação e gestão de listas
│       ├── views/
│       │   └── main_window.py     # Interface gráfica principal da aplicação
│       └── paths.py               # Centralização e resolução de caminhos de arquivos e diretórios
├── Arquitetura.md                 # Documentação detalhada da arquitetura do software
├── Normas.md                      # Padrões de código e convenções adotadas no projeto
├── Requisitos_Prioridade_Complexidade.ods # Levantamento de requisitos funcionais e não funcionais
├── requirements.txt               # Dependências Python necessárias para execução
└── LICENSE                        # Licença do projeto
```

**Instruções de execução**

1. Deve-se clonar o repositório do github
2. Deve-se criar um ambiente virtual python (venv), através do comando python3 -m venv .venv (ou equivalente)
3. Deve-se ativar o ambiente virtual (varia de acordo com o SO e terminal utilizado {bash, fish, etc...}
4. Usar o comando pip install -r requirements.txt para baixar as dependências do programa
5. Após isso deve-se exportar um token de acesso do TMDB e sua chave de API, através de: export TMDB_API_KEY="<insira aqui sua chave>" e export TMDB_TOKEN="<insira aqui seu token de acesso>" ou comando equivalente a depender do sistema operacional
6. E por fim, executar o main_window.py
