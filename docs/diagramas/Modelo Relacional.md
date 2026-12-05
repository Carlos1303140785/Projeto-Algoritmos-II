``` 
Midia {id_midia, id_tmdb, caminho_capa, titulo, titulo_original, sinopse, nota, idioma_original, data_lancamento, status_favorito, tipo}
    id_midia - chave primária 
    tipo - 1: Filme, 2: Série
    (id_tmdb, tipo) - únicos

Filme {id_midia, duracao}
    id_midia - chave primária e estrangeira referenciando Midia

Serie {id_midia, n_episodios, n_temporadas}
    id_midia - chave primária e estrangeira referenciando Midia

Genero {id_genero, nome}
    id_genero - chave primária
   
Diretorio {id_diretorio, nome}
    id_diretorio - chave primária

Possuir {id_genero, id_midia}
    id_genero - chave estrangeira referenciando Genero
    id_midia - chave estrangeira referenciando Midia
    (id_genero, id_midia) - chave primária

Conter {id_diretorio, id_midia, data_adicao}
    id_diretorio - chave estrangeira referenciando Diretorio
    id_midia - chave estrangeira referenciando Midia
    (id_diretorio, id_midia) - chave primária

Arquivo {id_arquivo, id_midia, caminho, rotulo}
    id_arquivo - chave primária
    id_midia - chave estrangeira referenciando Midia (ON DELETE CASCADE)
    (id_midia, caminho) - únicos
    caminho - caminho do vídeo no disco (o arquivo não é copiado)
    rotulo - nome exibido no seletor (por padrão, o nome do arquivo sem extensão)

Progresso {id_midia, id_arquivo}
    id_midia - chave primária e estrangeira referenciando Midia (ON DELETE CASCADE)
    id_arquivo - chave estrangeira referenciando Arquivo (ON DELETE SET NULL)
    guarda o último arquivo reproduzido de cada mídia (filme ou episódio)
```

**Relacionamentos novos**
- Vincular: Midia 1 : N Arquivo. Um filme costuma ter um arquivo; uma série tem um por episódio.
- Reproduzir: Midia 1 : 1 Arquivo (participação parcial da mídia). Vira a tabela Progresso.
