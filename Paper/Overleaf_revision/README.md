# Overleaf manuscript

For a new Overleaf project, upload the ZIP as a project and select `main.tex`.
The manuscript uses the report class and a BibTeX bibliography.

For an existing report, each numbered TeX file contains one complete chapter.
Replace the corresponding chapter content or copy the six `\input` lines from
`main.tex`. Keep only one copy of each chapter and label. The abstract is in
`main.tex`. The bibliography keys are in `references.bib`. Merge those entries
if your project already has a bibliography, and copy both PNGs into `figures/`.
The required packages and bibliography commands appear in `main.tex`.

Chapters 1–3 follow the supplied manuscript. Chapter 4 reports static
validation. Chapter 5 describes the native coupling and the subsequent
fractional-demand extension. Chapter 6 reports the experiments and their
limitations. The large Test 1 run used whole-cell demand through minute 66.
