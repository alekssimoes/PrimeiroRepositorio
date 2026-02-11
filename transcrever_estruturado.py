#!/usr/bin/env python3
"""Converte uma transcrição bruta em um documento estruturado em Markdown."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

TIMESTAMP_RE = re.compile(r"\[?(?P<ts>(?:\d{1,2}:)?\d{1,2}:\d{2})\]?")
SPEAKER_RE = re.compile(r"^(?P<speaker>[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç\- ]{1,40}):\s*(?P<text>.+)$")


@dataclass
class Entry:
    timestamp: str | None
    speaker: str | None
    text: str


def normalize_line(line: str) -> str:
    replacements = {
        " tipo ": " ",
        " né ": " ",
        " então ": " ",
    }
    cleaned = f" {line.strip()} "
    for k, v in replacements.items():
        cleaned = cleaned.replace(k, v)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip(" ")


def parse_transcript(lines: Iterable[str]) -> list[Entry]:
    entries: list[Entry] = []
    current_ts: str | None = None

    for raw in lines:
        line = normalize_line(raw)
        if not line:
            continue

        ts_match = TIMESTAMP_RE.search(line)
        if ts_match:
            current_ts = ts_match.group("ts")
            line = (line[: ts_match.start()] + line[ts_match.end() :]).strip(" -")

        speaker = None
        speaker_match = SPEAKER_RE.match(line)
        if speaker_match:
            speaker = speaker_match.group("speaker").strip()
            line = speaker_match.group("text").strip()

        if line:
            entries.append(Entry(timestamp=current_ts, speaker=speaker, text=line))

    return entries


def ts_to_seconds(ts: str) -> int:
    parts = [int(p) for p in ts.split(":")]
    if len(parts) == 2:
        mm, ss = parts
        return mm * 60 + ss
    hh, mm, ss = parts
    return hh * 3600 + mm * 60 + ss


def format_duration(seconds: int) -> str:
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def detect_type(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["professor", "aula", "exercício", "aluno"]):
        return "aula"
    if any(k in t for k in ["host", "episódio", "podcast"]):
        return "podcast"
    if any(k in t for k in ["reunião", "pauta", "time", "sprint"]):
        return "reunião"
    if any(k in t for k in ["palestra", "plateia"]):
        return "palestra"
    return "conteúdo gravado"


def first_sentences(entries: list[Entry], n: int = 4) -> list[str]:
    sentences: list[str] = []
    for e in entries:
        for sentence in re.split(r"(?<=[.!?])\s+", e.text):
            s = sentence.strip()
            if len(s) >= 25:
                sentences.append(s)
            if len(sentences) >= n:
                return sentences
    return sentences


def extract_items(entries: list[Entry], pattern: str) -> list[str]:
    rx = re.compile(pattern, flags=re.IGNORECASE)
    return [e.text for e in entries if rx.search(e.text)]


def group_by_topic(entries: list[Entry]) -> list[tuple[str, list[Entry]]]:
    groups: list[tuple[str, list[Entry]]] = []
    current_label = "[00:00] Introdução"
    current_entries: list[Entry] = []

    for e in entries:
        if e.timestamp and (not current_entries or e.timestamp != current_entries[-1].timestamp):
            if current_entries:
                groups.append((current_label, current_entries))
                current_entries = []
            current_label = f"[{e.timestamp}] Tópico"
        current_entries.append(e)

    if current_entries:
        groups.append((current_label, current_entries))

    return groups[:8]


def render(entries: list[Entry], title: str) -> str:
    full_text = " ".join(e.text for e in entries)
    participants = [e.speaker for e in entries if e.speaker]
    participant_counts = Counter(participants)
    participant_list = ", ".join(sorted(participant_counts)) if participant_counts else "Não identificado"

    timestamps = [ts_to_seconds(e.timestamp) for e in entries if e.timestamp]
    duration = format_duration(max(timestamps)) if timestamps else "Não identificado"
    content_type = detect_type(full_text)

    summary_lines = first_sentences(entries)
    if not summary_lines:
        summary_lines = ["Transcrição processada sem conteúdo textual suficiente para resumo automático."]

    decisions = extract_items(entries, r"\b(decid|aprovad|definid|acord)\w*")
    actions = extract_items(entries, r"\b(vou|vamos|fazer|entregar|enviar|prazo|até|responsável)\b")
    questions = [e.text for e in entries if "?" in e.text]
    metrics = extract_items(entries, r"\b\d+[\d.,]*%?|r\$\s?\d+[\d.,]*|kpi|métrica\b")

    groups = group_by_topic(entries)

    out: list[str] = []
    out.append(f"# {title}")
    out.append("")
    out.append(f"**Data:** {date.today().isoformat()}")
    out.append(f"**Duração:** {duration}")
    out.append(f"**Participantes:** {participant_list}")
    out.append(f"**Tipo:** {content_type}")
    out.append("")
    out.append("---\n")
    out.append("## 📋 Resumo Executivo")
    for s in summary_lines[:5]:
        out.append(f"- {s}")

    out.append("\n---\n")
    out.append("## 🎯 Conteúdo Principal\n")

    for label, chunk in groups:
        out.append(f"### {label}")
        for e in chunk[:6]:
            line = e.text
            if e.speaker:
                line = f"**[{e.speaker}]**: {line}"
            out.append(f"- {line}")
        out.append("")

    if decisions:
        out.append("**Decisões tomadas**")
        for d in decisions[:5]:
            out.append(f"- {d}")
        out.append("")

    if metrics:
        out.append("📊 **MÉTRICA/KPI**")
        for m in metrics[:5]:
            out.append(f"- {m}")
        out.append("")

    out.append("---\n")
    out.append("## 💡 Principais Conclusões")
    conclusions = (decisions + summary_lines)[:4]
    for c in conclusions or ["Sem conclusões explícitas identificadas automaticamente."]:
        out.append(f"- {c}")

    out.append("\n---\n")
    out.append("## ✅ Próximos Passos")
    for a in actions[:6] or ["Definir ações, responsáveis e prazos com base na revisão humana da transcrição."]:
        out.append(f"- [ ] {a}")

    out.append("\n---\n")
    out.append("## 📚 Glossário")
    out.append("- **KPI**: Indicador-chave de desempenho.")
    out.append("- **Follow-up**: Acompanhamento após definição de ações.")
    out.append("- **Pauta**: Lista dos tópicos de uma reunião/conteúdo.")

    out.append("\n---\n")
    out.append("## 🔗 Referências Mencionadas")
    out.append("\n**Links/Ferramentas:**")
    links = re.findall(r"https?://\S+", full_text)
    if links:
        for link in links[:8]:
            out.append(f"- {link}")
    else:
        out.append("- Não identificado na transcrição.")

    out.append("\n**Pessoas/Empresas citadas:**")
    if participant_counts:
        for p in sorted(participant_counts):
            out.append(f"- {p}")
    else:
        out.append("- Não identificado.")

    out.append("\n---\n")
    out.append("## ❓ Questões em Aberto")
    for q in questions[:6] or ["Não foram detectadas perguntas explícitas com ponto de interrogação."]:
        out.append(f"- {q}")

    out.append("\n---\n")
    out.append("## 📖 Tópicos para Aprofundamento")
    topics = extract_items(entries, r"\b(risco|arquitetura|orçamento|cliente|qualidade|estratégia)\b")
    for t in topics[:5] or ["Refinar decisões e plano de ação com validação dos participantes."]:
        out.append(f"- {t}")

    return "\n".join(out).strip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Estrutura transcrição bruta em Markdown")
    parser.add_argument("input", type=Path, help="Arquivo de entrada com transcrição bruta")
    parser.add_argument("-o", "--output", type=Path, help="Arquivo de saída .md")
    parser.add_argument("--title", default="Transcrição Estruturada", help="Título do documento")
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8")
    entries = parse_transcript(text.splitlines())
    result = render(entries, args.title)

    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)


if __name__ == "__main__":
    main()
