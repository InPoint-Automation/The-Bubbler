# Bubbler

<p align="center" width="40%">
<img alt="Icon" src="./img/TheBubbler.png" width="40%" />
</p>

## Description

Balloon a PDF print, classify callouts, and fill inspection sheets. 
Free, open source, fully offline.

## Features

- Click a callout to balloon it - automatically fills number/nominal/tolerance/fits/etc
- Works fully offline
- Handles dimensions, threads, GD&T, fits, surface finish, holes, and more
- Fills in tolerances automatically (ISO 2768, ISO 286 fits)
- Enter measurements in the program directly, including expressions for differential measurements
- Export inspection sheet and the ballooned PDF
- Flag out-of-tolerance results
- Custom trained region and symbol detector models included
- Can also leverage a VLM (requires internet to download model from Hugging Face)
- Optional 3D STEP part preview for the inspection-report header and the recent-files list

## Requirements

- Linux, Windows, or macOS. Prebuilt binaries need no Python.
- From source: Python 3.10 to 3.12.

## Installation

Download the binary for your OS from [Releases](https://github.com/InPoint-Automation/The-Bubbler/releases). No Python needed.
- Windows: run `Bubbler.exe`, or unzip `Bubbler-windows-portable.zip` and run `Bubbler\Bubbler.exe`
- Linux: `chmod +x Bubbler-x86_64.AppImage && ./Bubbler-x86_64.AppImage` (may need `libfuse2`)
  - or `tar xzf Bubbler-linux-portable.tar.gz && ./Bubbler/Bubbler`
- macOS: open `Bubbler.app` (unsigned, right-click then Open)

From source: see [DEV.md](DEV.md).

## Usage

Open a drawing, click to place bubbles.

You can measure in the program or externally.

Save exports the ballooned PDF and `.xlsx` inspection report sheet.

<p align="center" width="80%">
<img alt="Bubbler screenshot" src="./img/example.png" width="80%" />
</p>

## Contributing

Feel free to fork this project or contribute a PR.
Build and Windows packaging instructions are in the developer readme [DEV.md](DEV.md).

## Licenses

### Main code

This project is licensed under the GPLv3+

See [LICENSE](LICENSE) file for details.

### Third-Party Components

Full license texts for all bundled and depended-on components are in the
[Third Party Licenses](Third%20Party%20Licenses/) directory.

Bundled assets:

- [Lucide](https://github.com/lucide-icons/lucide) - ISC License (portions derived from [Feather](https://github.com/feathericons/feather), MIT) - Toolbar and ribbon icons, recolored at runtime into Qt icons

Runtime dependencies (installed via `pip`, compiled into the binaries by Nuitka):

- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) - AGPL-3.0 License - PDF parsing, rendering, and text/word-box extraction
- [PySide6 (Qt for Python)](https://www.qt.io/qt-for-python) - LGPL-3.0 License - GUI framework. Qt ships several licenses [Third Party Licenses/pyside6](Third%20Party%20Licenses/pyside6/)
- [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) - MIT License - Reading and writing the `.xlsx` inspection sheet
- [NumPy](https://github.com/numpy/numpy) - BSD-3-Clause License - Array and numerical operations
- [Pillow](https://github.com/python-pillow/Pillow) - HPND License - Image handling and the software renderer for part previews [Third Party Licenses/pillow](Third%20Party%20Licenses/pillow/)
- [ONNX Runtime](https://github.com/microsoft/onnxruntime) - MIT License - Runs the detector and reader `.onnx` models
- [RapidOCR](https://github.com/RapidAI/RapidOCR) - Apache-2.0 License - OCR engine (ships its own ONNX models)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) - Apache-2.0 License - PP-OCRv4 OCR engine and PaddleOCR-VL reader
- [PaddlePaddle](https://github.com/PaddlePaddle/Paddle) - Apache-2.0 License - Runtime backing the PaddleOCR readers
- [tokenizers](https://github.com/huggingface/tokenizers) - Apache-2.0 License - Tokenizer for the Florence-2 reader
- [OpenCV (opencv-python)](https://github.com/opencv/opencv-python) - Apache-2.0 License - Image processing [Third Party Licenses/opencv-python](Third%20Party%20Licenses/opencv-python/)
- [pyclipper](https://github.com/fonttools/pyclipper) - MIT License - OCR post-processing [Third Party Licenses/pyclipper](Third%20Party%20Licenses/pyclipper/)
- [Shapely](https://github.com/shapely/shapely) - BSD-3-Clause License OCR post-processing [Third Party Licenses/shapely](Third%20Party%20Licenses/shapely/)
- [imageio](https://github.com/imageio/imageio) - BSD-2-Clause License - Image reading [Third Party Licenses/imageio](Third%20Party%20Licenses/imageio/)

Optional:

- Weights - [Florence-2-base-ft](https://huggingface.co/onnx-community/Florence-2-base-ft) (MIT License) and [PaddleOCR-VL / PP-OCRv4](https://github.com/PaddlePaddle/PaddleOCR) (Apache-2.0 License) - downloaded from Hugging Face into `~/.bubbler/models` when a VLM/OCR reader is enabled
- GPU acceleration on Linux - [onnxruntime-gpu](https://github.com/microsoft/onnxruntime) (MIT License), CUDA/cuDNN wheels - installed into `~/.bubbler/`
- 3D STEP preview - [OCP](https://github.com/CadQuery/OCP) (Apache-2.0 License), Python binding of [Open CASCADE Technology](https://dev.opencascade.org/) (LGPL-2.1 with an additional exception) - installed into `~/.bubbler/` to read and tessellate the STEP part. 
- The 3D pack also carries the [Python](https://www.python.org/) embeddable runtime (PSF License) and NumPy; licenses in the pack's `licenses/` folder and in [Third Party Licenses/ocp](Third%20Party%20Licenses/ocp/), [Third Party Licenses/opencascade](Third%20Party%20Licenses/opencascade/), [Third Party Licenses/python](Third%20Party%20Licenses/python/). 
- The pack ships Open CASCADE Technology 7.9.3. Source at [Open-Cascade-SAS/OCCT, tag V7_9_3](https://github.com/Open-Cascade-SAS/OCCT/tree/V7_9_3)

Training also uses
[Ultralytics](https://github.com/ultralytics/ultralytics) (AGPL-3.0),
[PyTorch](https://github.com/pytorch/pytorch) (BSD-3-Clause), `onnx` and `onnxsim`

The detector models shipped under `bubbler/models/` (`gdt_symbols.onnx`,
`gdt_regions.onnx`) are trained by InPoint Automation and released under the
project's GPLv3+.

## Credits

This project was developed by InPoint Automation Sp. z o.o.
https://inpointautomation.com/

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the full version history.
