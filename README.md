# pdf-struct-extract

PDF를 구조적 Markdown으로 변환합니다. 색상 감지, 이미지 위치 마커, 표 중복 열 제거를 지원합니다.

LLM/RAG 파이프라인에서 PDF를 사전 처리하여 토큰 사용량을 절감하기 위해 만들어졌습니다.

## Features

- **구조 보존 변환**: pymupdf4llm 기반으로 표, 제목, 목록 구조를 Markdown으로 변환
- **색상 감지**: PDF 텍스트의 빨강/파랑/주황 색상을 🔴🔵🟠 마커로 추출
- **이미지 위치 마커**: 이미지가 있던 위치를 `[Image: p.N - img0 (WxH)]` 형식으로 표시
- **표 중복 열 제거**: PDF 병합 셀로 인한 중복 열을 자동 감지/제거
- **GNN 레이아웃 분석**: `pymupdf-layout` 설치 시 자동 활성화 (표/제목 인식 향상)

## Installation

```bash
# 기본 설치
pip install git+https://github.com/waterple/pdf-struct-extract.git

# GNN 레이아웃 분석 포함 (권장)
pip install "pdf-struct-extract[layout] @ git+https://github.com/waterple/pdf-struct-extract.git"
```

### Dependencies

- `pymupdf` >= 1.25.0
- `pymupdf4llm` >= 0.3.0
- `pymupdf-layout` >= 1.25.0 (optional, for enhanced layout analysis)

## Usage

### CLI

```bash
# 기본 변환
pdf-extract document.pdf output.md

# 이미지 마커 포함
pdf-extract lecture.pdf notes.md --image-prefix lecture

# stdout으로 출력
pdf-extract document.pdf -

# 표 중복 열 제거 비활성화
pdf-extract document.pdf output.md --no-dedup

# 조용한 모드 (통계 출력 안함)
pdf-extract document.pdf output.md -q
```

### Python API

```python
from pdf_extract import extract_pdf

# 기본 사용
result = extract_pdf("document.pdf", "output.md")
print(result["stats"])  # {"pages": 12, "chars": 15000, ...}

# 이미지 마커 포함 + 메모리에서만 처리
result = extract_pdf("document.pdf", image_prefix="doc")
markdown = result["markdown"]

# 커스텀 색상 규칙
custom_rules = {
    "red": lambda r, g, b: r > 0.7 and g < 0.2 and b < 0.2,
    "green": lambda r, g, b: r < 0.3 and g > 0.6 and b < 0.3,
}
result = extract_pdf("document.pdf", "output.md", color_rules=custom_rules)
```

### 개별 모듈 사용

```python
import fitz
from pdf_extract import classify_color, extract_colored_spans, dedup_table

# 색상 감지만 사용
doc = fitz.open("document.pdf")
page = doc[0]
colors = extract_colored_spans(page)
print(colors["red"])  # ["important text", "key concept", ...]

# 표 중복 제거만 사용
messy_table = "|A|A|A|\n|---|---|---|\n|1|1|1|"
clean = dedup_table(messy_table)
print(clean)  # "|A|\n|---|\n|1|"
```

## Output Format

```markdown
1

> **[Color highlights - Page 1]**
> 🔴 Important concept to remember
> 🔵 Previously tested topic

## Chapter Title

| Column A | Column B |
|---|---|
| data 1 | data 2 |

[Image: p.1 - img0 (800x600)] -> prefix_p0_img0.png
```

### 색상 마커

| 마커 | 의미 |
|---|---|
| 🔴 | 빨강 텍스트 (R>0.6, G<0.3, B<0.3) |
| 🔵 | 파랑 텍스트 (R<0.3, G<0.3, B>0.6) |
| 🟠 | 주황 텍스트 (R>0.6, 0.15<G<0.7, B<0.3) |

### 이미지 마커

`[Image: p.{display_page} - img{index} ({width}x{height})] -> {prefix}_p{0indexed_page}_img{index}.png`

- `display_page`: 1-indexed (사람이 읽는 페이지 번호)
- `0indexed_page`: 0-indexed (PyMuPDF 파일명 규칙)
- 50px 미만 이미지와 페이지 95% 이상 배경 이미지는 자동 제외

## Layout Mode

`pymupdf-layout`이 설치되어 있으면 자동으로 GNN 기반 레이아웃 분석이 활성화됩니다.

**개선 효과:**
- 표 인식 정확도 향상
- `##` Markdown 헤딩 자동 감지
- 메타데이터 (날짜, 저자 등) 추출 개선
- 이미지가 많은 페이지에서 텍스트 추출량 +12~85% 증가
- 헤더/푸터 자동 감지

```python
from pdf_extract import has_layout_mode
print(has_layout_mode())  # True if pymupdf-layout is installed
```

## License

MIT
