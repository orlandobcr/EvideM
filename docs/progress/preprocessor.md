# Preprocessor Progress

Status: Stable (unit-tested), improvements pending on section detection and OCR cleanup.

Highlights:
- Unicode normalization and encoding fixes for Spanish
- OCR artifact removal and whitespace normalization
- Clinical section detection and sentence splitting

Open Items:
- Improve detection for headers like ANAMNESIS, MEDICAMENTOS, LABORATORIO
- Remove page headers like "Página X de Y" and underlines consistently

Tests:
- Unit:  (some failures in section and OCR tests)
