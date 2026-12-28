# FILE-to-file progress

## 2026-11-25 — PDF → JPG correction

User report: converted images look pixelated and PDF → JPG produces PNG.
Installed Nautilus launcher points to `/home/nong_ing/Projects/FILE-to-file`.
Baseline Git HEAD: `6b88066`; working tree was clean before this fix.
Development and tests isolated under `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/FILE-to-file`.

### Changes
- `core/pdf_doc.py`: map JPG/JPEG to Poppler's `-jpeg`; default rendering 300 DPI, JPEG quality 95; retain PNG support. Render fallback pages in a temporary directory, return only newly created images in numeric order, and preserve previous output files. Report document conversion failures with nonzero exit status.
- `core/ui_dialog.py`: request Zenity's format key column explicitly; honor cancellation and failed selection; never silently convert to the first option if no dialog is available.
- `core/auto_convert.py`: show 300 DPI in the existing PDF image choices.
- `tests/test_pdf_images.py`: regressions for actual JPEG encoding, resolution, repeat conversion, JPEG alias, numeric page order, CLI failure status and format selection.
- No dependencies installed, no architecture changes, no changes to input documents or menu configuration.

### Validation
- Before patch: `PATH=/usr/bin:/bin python3 -m unittest tests.test_pdf_images -v` — exit 1, 6 of 7 initial regression cases failed.
- After patch, including multi-page test: same command — exit 0, all 8 cases passed, using real system Poppler.
- `PATH=/usr/bin:/bin python3 -m unittest discover -v` — exit 1, 12 cases at time of run, 11 passed; existing Office/PDF case failed when LibreOffice returned exit 1. Rerunning that exact case against the original checkout also returned exit 1. Final multi-page case was added and passed after this run.
- Real CLI: `/usr/bin/python3 -m core.pdf_doc pdf_to_jpg <synthetic PDF>` — exit 0; Pillow identified JPEG, 2400 × 1200 pixels, 300 × 300 DPI. Original fixture retained.
- `git diff --check` — exit 0.

### Limits and next step
- PyMuPDF and pdf2docx are absent from the system Python; actual PDF image tests used Poppler. PyMuPDF branch not exercised against a live PyMuPDF installation.
- GTK/Zenity selection regression uses mocks; actual Nautilus clicks and the user's own PDF remain to be verified by retrying the existing menu.
- Higher render DPI does not restore detail missing in an originally low-resolution scanned PDF.
- Backup of replaced files is under `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/filetofile-deployment-backup`; deployment manifest records before/after checksums. Restore only recorded files to roll back; files originally absent may be removed.

### Deployment completed
- Applied only the five recorded files to the existing checkout after backing up and checking original hashes. Nautilus menu and config unchanged.
- Installed checkout: `PATH=/usr/bin:/bin python3 -B -m unittest tests.test_pdf_images -v` — exit 0, all 8 passed.
- Existing runner with Nautilus selection environment: `bash scripts/run_action.sh core.pdf_doc pdf_to_jpg` — exit 0, actual JPEG, 2400 × 1200 pixels, 300 DPI; previous outputs retained. This exercised the installed runner without interacting with a live file-manager window.
- Next: retry PDF → JPG from Nautilus using the actual source PDF. Office/LibreOffice and unrelated SVG issues are separate from this PDF/JPG patch.

## 2026-11-25 — Full debug follow-up

User requested a complete debug pass across the existing application. Work isolated at
`/home/nong_ing/Documents/Codex/2026-11-25/9v/work/full-debug/FILE-to-file`.
The earlier PDF/JPG patch and its history are preserved above.

### Confirmed fixes
- Runner: consume module/action before gathering files, prefer explicit argv so newline-containing filenames remain intact, retain relative paths, and load the project's own core modules instead of a similarly named package in the selected directory.
- Detection/dispatch: recognized MIME wins over a misleading extension; validate selections and common batch actions; EPUB uses its existing converter; expose the already-implemented GIF/APNG actions without duplicate choice keys; preserve nonzero child exit status and distinguish missing GUI from cancellation.
- Images: honor EXIF orientation; normalize SVG/HEIC decoder output through the requested image encoder; retry an available decoder after another fails; preserve existing SVG/HEIC output files; embed actual PNG bytes in SVG; reserve monochrome tracing for 1-bit inputs and use temporary PNM files without touching neighboring files.
- Documents: preserve existing Office/EPUB outputs; isolate LibreOffice profile and generated files; require real nonempty output; remove unreliable PDF→DOCX/EPUB fallbacks; close PDF→DOCX converter even on failure. Merge operations fail if any selected file is unreadable instead of silently losing inputs. Flatten image transparency onto white and improve image-to-PDF JPEG encoding quality.
- Media/GIF: return errors for missing/corrupt files and unknown actions, preserve decoder diagnostics, remove incomplete output, avoid enlarging small videos into blurry GIFs, pad odd/tiny GIF sizes for H.264 instead of cropping them, and preserve existing APNG files.
- UI/notifications: escape filename markup, handle exceptions inside GTK activation callbacks, keep errors visible in stderr, support Wayland error dialogs, bound notification waits.
- Install scripts: check required Pillow before changing installation, report optional backends instead of silently installing packages, generate the current launcher name, and handle legacy uninstall directories cleanly.
- README documents actual backend requirements and raster/SVG behavior. No packages installed; no new formats, services, or remote publication added.

### Reproduction and validation
- New regression baseline against the pre-debug implementation: 22 test methods failed (26 failure records including subtests), installer tests 4/4 failed, additional runtime-edge tests 8/8 failed. The first CLI workflow run against the staged patch caught two further faults (headless false success and newline selection); both corrected and rerun.
- Final full suite: `PATH=/usr/bin:/bin python3 -B -m unittest discover -v` outside sandbox, exit 1: 51 tests, 50 passed, 1 existing integration case errors at PDF→DOCX because `pdf2docx` is absent. No test was skipped, weakened, or marked passed for unavailable dependencies.
- Regression groups independent of optional Office/Word integration: 42 tests passed; CLI workflow adds 4 real subprocess cases, all passed. Existing image/media/detection/unique-path tests also passed in full suite.
- Real conversion matrix: 38 checks passed, 0 failed, 3 unavailable backend routes (PDF→DOCX, PDF→EPUB, EPUB→PDF). Includes JPEG magic/dimensions, FFprobe codec checks, frame counts, repeated conversions and input checksums. Matrix outputs in `work/full-debug/matrix/results.json`.
- Additional real Office matrix: 9 checks passed (CSV, XLSX, XLS, ODS, ODP, PPTX, PPT, TXT, MD → PDF); output text checked with pdftotext and original checksums unchanged. `work/full-debug/office-matrix/results.json`.
- LibreOffice initially failed under sandbox with runtime/dconf restrictions. Isolated-profile conversion outside sandbox succeeded. This is separate from owning-code correctness and was not reported as a successful sandbox test.
- Python AST validation: 17 files passed. Bash syntax: 33 files passed. `git diff --check` passed.

### Remaining runtime limits / next step
- System Python lacks pdf2docx and PyMuPDF. PDF image conversion works with real Poppler; a live PyMuPDF backend has not been exercised.
- System has no ebook-convert/pandoc. PDF/EPUB conversions need suitable backends before acceptance. HEIC: pillow-heif is absent and ImageMagick does not list HEIC support; FFmpeg has not been validated with a true HEIC file. Controlled decoder stubs do not establish real HEIC acceptance or prove every possible decoder is absent.
- Real Nautilus/GTK window clicking and the user's actual failing PDF remain unverified. GUI callback, markup, fallback/cancel logic have automated tests; actual CLI/runner and output formats were tested.
- Installation/uninstallation were tested only in redirected temporary fixture directories; neither script was executed on the user's live setup.
- Existing menu/config continue to point to the same checkout. No Git commit or push. Deployment backup and checksums will be recorded below.

### Full-debug deployment completed
- Applied 18 checksum-checked files to the existing checkout. Originals backed up at `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/full-debug/deployment-backup`, with a before/after manifest. No installer/uninstaller or dependency installation run on live setup.
- Post-deployment: `PATH=/usr/bin:/bin python3 -B -m unittest tests.test_cli_workflow tests.test_pdf_images -v` — exit 0, all 12 passed from the installed checkout.
- Verified all 18 installed file hashes before finalizing this progress note.
- Installed runner resolved the existing saved config from a separate working directory and generated actual JPEG at 2400 × 1200 / 300 DPI; input checksum unchanged.
- Installed DOCX→PDF passed outside sandbox with readable expected text, preserved the existing PDF, and wrote a unique new output. Tested by importing core modules from the installed path.
- Final user-facing report, machine-readable results, complete patch and test logs are in `/home/nong_ing/Documents/Codex/2026-11-25/9v/outputs/FILE-to-file-full-debug-report.md` and its linked deliverables.
- Next: retry the actual PDF through Nautilus. Request approval before installing any optional Word/EPUB/HEIC dependencies; this debug pass did not install them. GUI click acceptance and true HEIC remain open.

## 2026-11-25 — All requested format extensions

User explicitly approved the entire proposed list: TIFF/BMP/TGA/JPEG2000 images;
FLAC/OPUS/M4A/AAC audio; MKV/MOV/AVI video; DOCX↔ODT/RTF/TXT and XLSX↔CSV/ODS.
Development isolated at `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/formats-extension/FILE-to-file`.

### Implementation
- `core/image_converter.py`: explicit TIFF deflate, TGA and lossless JP2 encoding, alpha preservation where supported, CLI actions. Existing BMP backend now available in Smart menu.
- `core/video_audio.py`: FLAC/Opus encoders and MKV/MOV/AVI containers with compatible video/audio codecs; keep MP4 API and original settings. AVI uses MPEG-4/MP3, MKV/MOV use H.264/AAC. Existing M4A/AAC encoders exposed in menu and launcher generator.
- `core/auto_convert.py`, `core/utils.py`: new options and MIME/extensions; Writer and Calc outputs are offered only for compatible families. Presentations retain their existing PDF conversion.
- `core/pdf_doc.py`: generalize existing isolated LibreOffice export without changing `office_to_pdf` signature; Writer DOCX/ODT/RTF/TXT UTF-8 and Calc XLSX/ODS/CSV. Verify actual output and preserve previous files.
- Spreadsheet CSV export: read sheet names from XLSX/ODS with standard-library ZIP/XML; one-sheet inputs use their only sheet. Multi-sheet inputs require explicit `--sheet N` or the sheet dialog; cancel creates no output. Use documented LibreOffice CSV tokens for a selected sheet, UTF-8 and BOM. Output filename includes sheet index for multi-sheet workbooks.
- CSV imports: require UTF-8 comma-separated CSV and keep cells as literal text, preserving leading zeroes/newlines/quoted values. CSV exports values, not formulas/formatting; XLSX↔ODS retains workbook sheets and formulas in the tested fixture.
- `core/ui_dialog.py`: sheet selection dialog using the already-available Zenity, with cancel/error handling. No new dependencies.
- `scripts/generate_scripts.py` and generated scripts: all new conversion actions available in source launchers; installed root menu continues using Smart Auto unchanged.
- Added `tests/format_fixtures.py` and `tests/test_format_extensions.py`; README documents formats, CSV behavior and CLI examples.

### Validation
- New feature suite: 14 tests pass, including real image encodings/pixel equality, alpha and overwrite protection; action/menu mapping; chosen-sheet indices; invalid sheet, cancellation and missing-GUI behavior.
- Real conversion matrix: 39 checks passed, 0 failed (exit 0). Includes all new image/audio/video formats and reverse conversions, six directions of DOCX↔ODT/RTF/TXT, XLSX↔ODS/CSV, CSV↔ODS, UTF-8 BOM, quoted/newline Thai CSV, leading zeroes, literal formula text, selected-sheet CLI, retained formulas in ODS↔XLSX, original input hashes, and FLAC PCM equality to source WAV.
- First matrix run caught a fixture expectation mismatch for ODS CSV text. The assertion was corrected to match the declared rich-text fixture and strengthened to check the complete row/BOM/value data; no production change was made to hide a failure.
- Full suite outside sandbox: `PATH=/usr/bin:/bin python3 -B -m unittest discover -v` — 65 tests, 64 passed, one integration error remains at PDF→DOCX because pdf2docx is absent (exit 1). No skips or weakened existing tests.
- Syntax checks and `git diff --check` passed. Actual Office testing used temporary profiles outside sandbox, preserving the earlier distinction between sandbox restrictions and runtime behavior.

### Limits / next step
- Live GTK/Nautilus clicks and the CSV sheet dialog have not been visually exercised; selection logic is tested with controlled subprocess responses. Actual conversions and CSV `--sheet` CLI were exercised.
- Previous optional PDF→Word/EPUB and real HEIC limitations remain outside this approved format list. No packages installed; no architecture/service/network integration changes or remote publication.
- LibreOffice may change complex layout between document formats. TXT and CSV intentionally do not retain document formatting.
- Official implementation references: https://help.libreoffice.org/latest/en-US/text/shared/guide/csv_params.html and https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html .
- Deployment backup and installed verification will be recorded below.

### 2026-11-26 — Final validation before deployment
- Added a regression for TXT containing comma-separated lines: libmagic calls it text/csv, but its explicit TXT extension must retain Writer targets. Reproduced the failure (exit 1), fixed Writer/Calc family selection and explicit UTF-8 text import, then reran the same case successfully (exit 0).
- Final matrix includes the real comma-containing TXT→DOCX case: all 39 checks passed. Final full suite: 65 tests, 64 passed, one unchanged optional PDF→DOCX dependency error.
- No drift detected in the existing installed files before preparing deployment. Deployment remains within the user's approved format list and uses the previously installed tools.

### 2026-11-26 — Format deployment completed
- Applied all 30 changed/new files to the existing checkout after validating original checksums. Backed up pre-existing files and absence records for new files under `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/formats-extension/deployment-backup`. No dependencies installed, no menu/config changes, no commit/push.
- Installed checkout: `PATH=/usr/bin:/bin python3 -B -m unittest tests.test_format_extensions tests.test_cli_workflow tests.test_pdf_images -v` — exit 0, 26/26 passed.
- Verified checksums and permissions of all 30 installed files, including executable bits for generated launchers.
- Executed installed JPEG2000/OPUS/MOV/ODT launchers from another working directory using the existing saved config. Checked image bytes, audio/video codecs, container and Thai document text. Installed CSV CLI with `--sheet 2` preserved the selected sheet, Thai/newline/quotes, UTF-8 BOM and leading zeroes. All six installed smoke checks passed and input hashes were unchanged.
- User-facing report, patch preserving executable permissions, test log and machine-readable results saved under the chat's outputs directory as `FILE-to-file-new-formats-report.md` and linked files.
- Use the existing Nautilus FILE-to-file menu again to see the new targets. Real desktop-click/CSV-dialog visual acceptance remains unverified; runtime conversions and selection logic passed. Existing optional PDF→DOCX/EPUB/HEIC limitations are unchanged and were not hidden.

## 2026-11-26 — Smart Auto readiness and all-option audit

User reported that Smart Auto offered targets which could not actually be converted and requested checking every option. GitHub status was answered: this work has not been committed/pushed. Work isolated at `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/auto-menu-fix/FILE-to-file`.

### Confirmed problem and fixes
- Previously, the menu used the entire format catalogue without checking installed tools, input streams or writer restrictions. Initial five focused regression cases all failed (missing PDF backends, silent video audio extraction, tiny ICO, different-size GIF batch and missing Office backend).
- Added `core/conversion_support.py`: per-request readiness checks with cached imports/listings/metadata. Image writers are tested with small in-memory samples using the actual encoder path and input mode/size. SVG/HEIC decoding uses the existing temporary decoder path when Pillow cannot open the source. No full-size pre-encoding or user output is created during these checks.
- Media checks inspect ffprobe streams and available FFmpeg decoders/encoders/muxers/filters. Silence removes audio-extraction choices, and unavailable codecs remove only their affected target. Handles the runtime's two-flag and older three-flag filter listings without hiding working formats.
- PDF/Office/EPUB targets require their real backends. pdfinfo validates readable PDF metadata when available; CSV is checked using the actual UTF-8 parser; multi-sheet CSV requires a usable sheet-picker context. Pandoc PDF fallback additionally requires its default pdflatex engine. Backend availability is measured in the same interpreter/PATH as the conversion child.
- `core/auto_convert.py` now filters after compatibility intersection, passes hidden-format details to the existing dialog, and reports reasons if nothing is ready. Image MIME remains authoritative for misnamed input files (a PNG named .csv still offers image→PDF).
- `core/ui_dialog.py` names hidden/unready formats; still-image exports from multi-frame inputs say they use only the first image. Equal-size still-image batch requirements are checked before offering animated GIF.
- `core/image_converter.py`: reject sub-16×16 ICO requests instead of reporting success with an empty icon; preserve paletted PNG transparency when writing TIFF/TGA. Both faults were reproduced before correction with narrow tests.
- `core/gif_converter.py`: reject a single-frame source for APNG and validate that output is actually multi-frame PNG; static GIF is not offered as APNG in Smart Auto. Direct CLI now fails rather than silently returning ordinary PNG. Reproduced before fixing.
- APNG collision regression fixture now uses an actual two-frame GIF and real APNG mock output, retaining all original non-overwrite assertions. No assertions were removed or relaxed.
- No new formats/dependencies, no service/config changes and no remote publication.

### Validation
- End-to-end Smart Auto path: every offered target across 23 representative input/menu cases: 144 main + 19 additional selections, all 163 passed (exit 0). Only the format/sheet click responses were simulated; child conversion commands and actual output checks ran unchanged. Checked suffix plus image/file format, archives, media codecs/containers, APNG frames and original hashes, not just existence.
- Inputs cover RGB/RGBA/CMYK/float TIFF/SVG/GIF/APNG/PDF/Writer/Calc/CSV/audio/video with and without sound, matching and mismatching image batches, misnamed images and single-frame GIF.
- Full suite outside sandbox: `PATH=/usr/bin:/bin python3 -B -m unittest discover -v` — 84 tests, 83 passed, one existing direct PDF→DOCX integration error because pdf2docx is absent (exit 1). That target is now hidden in Smart Auto. No skips or weakened legacy assertions.
- Focused readiness + feature + regression group passed (55 tests at its last run, before the final single-frame APNG CLI case was added). Final full suite includes the additional case.
- Narrow reproductions also caught palette-alpha loss (TIFF/TGA), empty ICO, ordinary PNG masquerading as APNG, and an incorrect prototype filter for a PNG named .csv. Same assertions rerun after correction.
- Main and additional machine-readable results: `work/auto-menu-fix/matrix/results.json` and `work/auto-menu-fix/extra-matrix/results.json`.

### Limits and next step
- Readiness checks do not guarantee that every damaged/complex file will decode fully; actual backend failures remain nonzero with diagnostics. PDF/Office layout and precision are limited by the original backends.
- No live desktop clicks/visual UI acceptance; menu and sheet selections were controlled test responses, while conversion was real. True HEIC acceptance remains unverified without a supplied real HEIC sample/working decoder.
- Reference for Pandoc's default PDF engine: https://pandoc.org/MANUAL.html#option--pdf-engine .
- Deployment backup and installed checks will be recorded below. GitHub remains unpushed.

### 2026-11-26 — Smart Auto patch deployed
- Applied 9 changed/new files with before/after checksums and permissions. Pre-existing files and absence records for the two new files are backed up at `/home/nong_ing/Documents/Codex/2026-11-25/9v/work/auto-menu-fix/deployment-backup`. New support module is written before the Auto caller, with automatic rollback on write failure.
- Installed regression subset: `PATH=/usr/bin:/bin python3 -B -m unittest tests.test_auto_menu_readiness tests.test_format_extensions tests.test_cli_workflow tests.test_pdf_images tests.test_debug_regressions.DebugRegressionTests.test_gif_to_apng_preserves_existing_png -v` — 46/46 passed, exit 0.
- Installed Smart Auto smoke: five checks passed using real child conversion commands. PDF only offered PNG/JPG and produced actual JPEG; tiny ICO was absent; silent video excluded audio and produced MP4; animated GIF produced real multi-frame PNG; paletted PNG retained alpha in TGA. All inputs retained original hashes.
- User-facing report, combined matrix results, complete patch and test log saved in the chat outputs as `FILE-to-file-auto-menu-report.md` and linked files.
- Physical desktop clicks remain unverified; controlled selection responses were used. No dependencies installed, no menu/config relocation, no Git commit/push. GitHub publication is still pending.

## 2026-12-28 — CI repair and Windows desktop installer suite

### Changes
- `scripts/run_action.sh` and `tests/test_cli_workflow.py`: support `FILE_TO_FILE_PYTHON` override and project `.venv/bin/python` fallback so CI runners using `setup-python` (and local `.venv` setups) invoke the active interpreter containing Pillow instead of failing on bare `/usr/bin/python3`.
- `core/auto_convert.py`: added magic-byte + `mimetypes` fallback in `detect_file_type()` when POSIX `file` is unavailable (Windows), plus `get_ready_options_for_files()` and in-process `execute_conversion()` so frozen Windows builds convert without spawning `sys.executable -m`.
- `app.py` and `core/windows_gui.py`: added cross-platform Tkinter desktop GUI with live smart target filtering, backend availability summary, background conversion worker, progress bar, open-output-folder action, `--smoke-test`, `--verify-install`, and `WINDOWS_APP_DIAGNOSTICS` capture.
- `assets/logo.png`, `assets/app.ico`, `packaging/`, `scripts/build_windows.py`, `scripts/verify_windows_install.py`, `.github/workflows/windows-installer.yml`, `docs/WINDOWS_INSTALLER.md`, `docs/WINDOWS_VALIDATION.md`, `AGENTS.md`, `.agents/skills/file-to-file-maintenance/SKILL.md`: added per-user Windows Inno Setup packaging (Start Menu + Send To shortcuts, Tcl 9 runtime hook, corresponding source archive, Defender scan, SHA-256 checksums) matching the suite standard.
- `tests/test_windows_desktop.py`: added cross-platform MIME magic fallback, in-process conversion, and readiness tests.

### Validation
- `.venv/bin/python -m unittest discover -s tests -v`: 87 tests OK (exit 0).
- Windows installer workflow and installed binary verification pending GitHub Actions run after push; real Windows desktop acceptance remains separate from CI.

## 2026-11-26 — GitHub publication authorized

- User explicitly requested committing and pushing the completed FILE-to-file changes to GitHub, including the PDF/JPG fixes, converter regressions, approved additional formats and Smart Auto readiness filtering.
- Publication checkout: `work/auto-menu-fix/FILE-to-file`; destination: `https://github.com/n0ngXarm/FILE-to-file.git`, branch `main`.
- Rechecked remote `main` before committing: `6b88066b87850497c60c4cd7b1ca59b125aff692`, matching the local baseline. No remote changes to reconcile at this check.
- Re-ran `PATH=/usr/bin:/bin python3 -B -m unittest tests.test_auto_menu_readiness tests.test_format_extensions tests.test_cli_workflow tests.test_pdf_images tests.test_debug_regressions.DebugRegressionTests.test_gif_to_apng_preserves_existing_png -v`: 46/46 passed, exit 0. `git diff --check` passed.
- Existing full-suite limitation remains as recorded above: direct PDF-to-DOCX needs the absent optional pdf2docx package. No dependencies installed or tests weakened for publication. Live Nautilus clicks and true HEIC acceptance remain unverified.
- Verify the remote branch SHA after push and report its commit URL; GitHub Actions results require a separate runtime check.
