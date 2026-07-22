# Pipeline de Métricas de Chamadas - Zenvia (Pré-Vendas)

Pipeline que consome o relatório de chamadas da API Zenvia, cruza com o
cadastro de SDRs/times, agrega métricas por pessoa/dia e gera visões para
o time de pré-vendas montar planos de ação.

## Fluxo

```
API Zenvia (/chamada/relatorio)
        │
        ▼
  ingestao.py ───────► raw_archive/AAAA-MM/chamadas_AAAA-MM-DD.json
        │
        ▼ (join com dim_ramal.json)
  valida_archive_output.py ───► validated_archive/chamadas_validas_AAAA-MM.json
        │                       (+ relatorio_problemas.json)
        ▼ (filtra por dim_ramal ativo)
  output_week.py ───────► output_week/metricas_semanais_sdr.csv
        │
        ▼
  dashboard_apresentacao.py  ou  Google Sheets
```

## Scripts

| Script | O que faz |
|---|---|
| `gerar_dim_ramal.py` | Gera o `dim_ramal.json` inicial a partir de uma estrutura de times existente. Rodar só uma vez (ponto de partida); depois disso o arquivo é editado manualmente. |
| `ingestao.py` | Consome a API Zenvia paginada, dia a dia, enriquece com `dim_ramal.json` e grava o raw particionado por mês. |
| `valida_archive_output.py` | Lê o raw, deduplica por `id`, valida schema, isola registros com problema, grava a base validada. |
| `output_week.py` | Filtra só SDRs ativos no `dim_ramal.json`, agrega por pessoa/dia (com coluna de semana), grava o CSV final. |
| `dashboard_apresentacao.py` | Gera 3 blocos visuais (média diária por SDR, tempo falado, volume dia/semana/mês) a partir do CSV final. |
| `diagnostico_api.py` | Utilitário isolado para testar a API sem passar pelo pipeline - útil para depurar mudanças de schema. |

## Configuração

### 1. Variável de ambiente (token)

O token da Zenvia **nunca** fica hardcoded. Defina antes de rodar:

```powershell
$env:ZENVIA_TOKEN = "seu_token_aqui"
```

Ou crie um arquivo `.env` na raiz do projeto (requer `pip install python-dotenv`):

```
ZENVIA_TOKEN=seu_token_aqui
```

> `.env` está no `.gitignore` - nunca deve ser commitado.

### 2. Caminhos

Cada script tem uma seção `1. CONFIGURAÇÃO` no topo com os caminhos de pasta
(`PASTA_RAW`, `PASTA_VALIDADO`, `PASTA_SAIDA`, etc). Ajuste para a estrutura
local antes da primeira execução. Recomenda-se manter todos os scripts
apontando para a mesma raiz de projeto.

### 3. `dim_ramal.json`

Arquivo "vivo" com o mapeamento e-mail → time/nome/ativo. **É versionado no
git** (diferente das pastas de dados) porque:
- É pequeno e editado manualmente, não gerado pelo pipeline
- O histórico de commits vira auditoria de quem entrou/saiu de cada time

Formato:

```json
{
  "Team_NomeDoTime": {
    "gestor": "Nome do Gestor",
    "sdrs": [
      {"email": "pessoa@empresa.com", "nome": "Nome Completo", "ativo": true}
    ]
  }
}
```

Ao desligar alguém, marque `"ativo": false` em vez de remover a linha -
preserva a atribuição de time nas ligações históricas.

## Ordem de execução

```bash
python ingestao.py                    # roda com o período configurado no script
python valida_archive_output.py       # lê tudo que está em raw_archive/
python output_week.py                 # filtra e agrega, gera o CSV final
python dashboard_apresentacao.py      # opcional - gera os PNGs de apresentação
```

## Escopo atual

A ingestão traz **todas** as chamadas da conta Zenvia (nível empresa), mas
`output_week.py` filtra só quem está ativo no `dim_ramal.json` (hoje: 3 times
de pré-vendas). Chamadas fora desse escopo não são descartadas nos estágios
anteriores - ficam disponíveis em `validated_archive/` para quando o projeto
expandir para outros times/áreas.

## Problemas conhecidos / pontos de atenção

- O schema da API pode variar por conta/plano - os campos de resultado da
  ligação (status, duração, preço) ficam dentro de `destino`, não na raiz.
  Use `diagnostico_api.py` para conferir o schema real se algo vier zerado.
- E-mails não encontrados no `dim_ramal.json` aparecem como `NAO_MAPEADO`
  no raw/validado e são contabilizados (não descartados) - revise o resumo
  impresso ao final de cada execução.
