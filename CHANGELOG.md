# Changelog

## 0.1.0 — 2026-12-15

First public preview for Windows x64.

- Korean and English GUI; English diagnostic reports.
- Batch ZIP/VPK inspection; 7z/RAR conversion through system tar.
- PS Vita metadata and content-type detection; Vitamin warnings and filenames.
- Separate base, patch and DLC archives; flatten nested game roots.
- Structural files.db comparison, empty-directory restoration and optional
  preservation of excluded files in a separate Extras ZIP.
- ZIP32 output whenever the stored content fits; ZIP64 for larger content.
- Missing files and invalid sizes block affected content; originals preserved.
- Background processing, cancellation and non-overwriting output names.

Known limits: no decryption, no Vitamin-to-NoNpDrm conversion, no reconstruction
of missing game files, and no guarantee of Vita3K installation or playability.
RAR support depends on the system tar; no real RAR sample was available for
end-to-end validation. The binaries are unsigned.
