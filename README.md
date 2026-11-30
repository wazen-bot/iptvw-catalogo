# Catálogo das plataformas (IPTVW)

Arquivo `platforms.json` com a lista de títulos de cada plataforma de streaming no Brasil
(Netflix, Prime Video, Max, Disney+, Apple TV+, Globoplay, Paramount+), na ordem de popularidade.

- Gerado uma vez por dia pelo GitHub Actions (`.github/workflows/atualizar-catalogo.yml`), com o script `gerar_catalogo.py`.
- Fonte: JustWatch (Brasil).
- O app IPTVW baixa só este arquivo, em vez de cada TV consultar o JustWatch.

Não contém dados pessoais nem informações de servidor IPTV: só nomes e anos de filmes e séries.

Para atualizar na hora: aba **Actions** → "Atualizar catálogo das plataformas" → **Run workflow**.
