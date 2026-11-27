# Progressive Disclosure — 3 pattern cấu trúc file

> Đọc file này khi cần dựng cây thư mục skill thật. SKILL.md đã cover nguyên tắc — đây là ví dụ đầy đủ.

## Contents
- Pattern 1 — High-level guide + references
- Pattern 2 — Domain-specific organization
- Pattern 3 — Conditional details
- Structure longer reference files (ToC)
- Cây thư mục mẫu (đầy đủ)

---

## Pattern 1 — High-level guide + references

Dùng khi: 1 chủ đề, có phần cơ bản (luôn cần) + phần nâng cao (đôi khi).

````markdown
---
name: pdf-processing
description: Extracts text and tables from PDF files, fills forms, merges documents. Use when working with PDF files or when the user mentions PDFs, forms, or document extraction.
---

# PDF Processing

## Quick start
Extract text with pdfplumber:
```python
import pdfplumber
with pdfplumber.open("file.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```

## Advanced features
**Form filling**: See [FORMS.md](FORMS.md) for complete guide
**API reference**: See [REFERENCE.md](REFERENCE.md) for all methods
**Examples**: See [EXAMPLES.md](EXAMPLES.md) for common patterns
````

→ FORMS.md / REFERENCE.md / EXAMPLES.md chỉ nạp khi cần.

---

## Pattern 2 — Domain-specific organization

Dùng khi: nhiều domain rời nhau. User hỏi sales → chỉ đọc sales.md, không đụng finance/marketing.

```
bigquery-skill/
├── SKILL.md              (overview + điều hướng)
└── reference/
    ├── finance.md        (revenue, billing)
    ├── sales.md          (opportunities, pipeline)
    ├── product.md        (API usage, features)
    └── marketing.md      (campaigns, attribution)
```

````markdown
# BigQuery Data Analysis

## Available datasets
**Finance**: Revenue, ARR, billing → See [reference/finance.md](reference/finance.md)
**Sales**: Opportunities, pipeline → See [reference/sales.md](reference/sales.md)
**Product**: API usage, features → See [reference/product.md](reference/product.md)
**Marketing**: Campaigns, attribution → See [reference/marketing.md](reference/marketing.md)

## Quick search
```bash
grep -i "revenue" reference/finance.md
grep -i "pipeline" reference/sales.md
```
````

---

## Pattern 3 — Conditional details

Dùng khi: nội dung cơ bản hiện luôn, chi tiết nâng cao chỉ link.

```markdown
# DOCX Processing

## Creating documents
Use docx-js for new documents. See [DOCX-JS.md](DOCX-JS.md).

## Editing documents
For simple edits, modify the XML directly.

**For tracked changes**: See [REDLINING.md](REDLINING.md)
**For OOXML details**: See [OOXML.md](OOXML.md)
```

→ REDLINING.md / OOXML.md chỉ đọc khi user cần đúng tính năng đó.

---

## Structure longer reference files (ToC)

File phụ > 100 dòng → ToC ở đầu, để partial read (`head -100`) vẫn thấy toàn scope.

```markdown
# API Reference

## Contents
- Authentication and setup
- Core methods (create, read, update, delete)
- Advanced features (batch, webhooks)
- Error handling
- Code examples

## Authentication and setup
...
```

---

## Cây thư mục mẫu (đầy đủ)

```
pdf/
├── SKILL.md          (instructions chính — nạp khi kích hoạt)
├── FORMS.md          (form-filling — nạp khi cần)
├── reference.md      (API ref — nạp khi cần)
├── examples.md       (ví dụ — nạp khi cần)
└── scripts/
    ├── analyze_form.py   (CHẠY, không nạp vào context)
    ├── fill_form.py
    └── validate.py
```

**Nguyên tắc lặp lại:** reference 1 cấp từ SKILL.md · script execute (0 token) · tên file mô tả nội dung · forward-slash · file dài có ToC.
