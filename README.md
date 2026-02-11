# PrimeiroRepositorio

Repositório com materiais de apoio para transcrição estruturada.

## Conteúdo
- `PROMPT_TRANSCRICAO_ESTRUTURADA.md`: prompt completo para transcrição e estruturação de conteúdo de áudio/vídeo.
- `transcrever_estruturado.py`: script CLI para **executar** a estruturação automática de uma transcrição bruta em Markdown.

## Como executar
```bash
python3 transcrever_estruturado.py caminho/para/transcricao.txt -o saida.md --title "Nome do Conteúdo"
```

### Exemplo rápido
Arquivo de entrada (`transcricao.txt`):
```text
[00:00] Ana: Bom dia, vamos revisar a pauta do sprint.
[03:20] João: Definimos entregar o relatório até sexta.
[07:10] Ana: Orçamento aprovado em R$ 12.500 e meta de 15% de redução de custo.
```

Executar:
```bash
python3 transcrever_estruturado.py transcricao.txt -o resumo.md --title "Reunião de Planejamento"
```
