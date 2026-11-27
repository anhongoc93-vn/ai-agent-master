# /rag — Xây & Tối ưu Pipeline RAG (5 giai đoạn, A→Z)

> **Trigger**: user muốn build/sửa/tăng chất lượng một hệ thống RAG — "làm RAG", "RAG trả lời sai/thiếu", "chatbot đọc tài liệu", "retrieval kém", "giảm hallucination", "tối ưu vector store".
> **Output**: pipeline plan theo 5 giai đoạn + kỹ thuật chọn cho từng khâu + cách đo lường + vòng lặp cải thiện. Xuất `rag-plan-<app>.md` nếu user cần.
> **Luận điểm gốc**: RAG **≠** "vector store + LLM". Kết quả kém thường **không ở LLM** — mà ở 1 trong 5 giai đoạn. Tối ưu **từng khâu**, không đoán mò.

> Liên quan: đo chất lượng tự động → [[ai-eval-pipeline]] · thiết kế hệ thống lớn → [[system-design]] · logging/trace pipeline → [[observability]].

---

## 0. Discovery — hỏi trước khi build/sửa

| # | Câu hỏi | Ảnh hưởng |
|---|---------|-----------|
| D1 | RAG để làm gì? (Q&A tài liệu / chatbot support / search nội bộ / agent tool) | Quyết định độ chính xác cần, có cần citation không |
| D2 | Dữ liệu gì? (PDF, docs, code, bảng, web, ticket) + bao nhiêu (MB/GB, số doc) | Chọn chunking + có cần ANN (>100k vectors) không |
| D3 | Query của user thường **ngắn/mơ hồ** hay **rõ, nhiều điều kiện**? | Ngắn → Query Optimization (multi-query/HyDE); nhiều điều kiện → Decomposition |
| D4 | Ràng buộc: latency mục tiêu? chi phí token? on-prem hay cloud? | Re-rank + multi-query tăng latency/cost — cân nhắc |
| D5 | Đã có pipeline chưa, đang **sai** kiểu gì? (xem §7 chẩn đoán) | Sửa đúng khâu yếu, không rebuild cả hệ thống |
| D6 | Có metadata rõ (source/date/author/tag) không? | Có → Metadata filtering, Self-querying rất mạnh |
| D7 | Có nhiều nguồn dữ liệu tách biệt không? (FAQ vs Docs vs Code) | Có → Semantic Routing / Classifier routing |

> **Quy tắc:** đang **sửa** hệ thống có sẵn → đi thẳng §7 (chẩn đoán theo triệu chứng), đừng rebuild. **Xây mới** → §1→§6 theo thứ tự, bắt đầu tối giản (§8).

---

## 1. Kiến trúc — 5 giai đoạn

```
                 (offline, dựng store)
   Tài liệu ──► [1] INDEXING ──► Vector Store
                                     │ đọc
   User Query ─► [2] QUERY OPT ─► [3] RETRIEVAL ─► [4] POST-RETRIEVAL ─► [5] LLM GEN ─► Câu trả lời
```

- **[1] Indexing** chạy **offline** — chuẩn bị + embed dữ liệu vào store.
- **[2]→[5]** chạy **online** mỗi lần có query.
- Mỗi giai đoạn có bộ kỹ thuật riêng. Không giai đoạn nào "phụ" — khâu yếu nhất kéo tụt cả hệ thống.

---

## 2. [1] INDEXING — chuẩn bị dữ liệu (offline)

**Mục tiêu:** dữ liệu sạch, chunk thông minh **trước khi** embed. 80% chất lượng retrieval quyết định ở đây.

| Kỹ thuật | Làm gì | Khi nào dùng |
|---|---|---|
| **Chunk Optimization** | Chia đoạn cân bằng chi tiết ↔ ngữ cảnh | Luôn — nền tảng |
| **Parent Document Retrieval** | Lưu chunk nhỏ để tìm, trả về đoạn **cha** đầy đủ | Cần ngữ cảnh rộng hơn chunk (hợp đồng, tài liệu kỹ thuật) |
| **Multi-Representation Indexing** | Nhiều đại diện / 1 nội dung (summary + keywords + full) | Doc dài, nhiều chủ đề |
| **Self-Querying** | Sinh sẵn câu hỏi từ tài liệu để khớp query người dùng | Query ngắn/mơ hồ |

**Default/Tips:**
- Chunk size **256–512 tokens**; **overlap 10–20%** để giữ ngữ cảnh.
- **Metadata bắt buộc**: `source · date · author · tag` — để filter sau này (§4) và trích dẫn (§6).
- Bảng/số/code: chunk theo cấu trúc (dòng, hàm), **không** cắt cứng theo token.
- Chọn embedding model khớp domain + ngôn ngữ (đa ngôn ngữ → model multilingual).

---

## 3. [2] QUERY OPTIMIZATION — biến câu hỏi "tệ" thành "ngon"

**Mục tiêu:** sửa query trước khi vào retriever. Rẻ, hiệu quả cao khi user hỏi cụt/mơ hồ.

| Kỹ thuật | Làm gì | Khi nào dùng |
|---|---|---|
| **Multi-Query** | Sinh 3–5 biến thể của câu hỏi | Query ngắn, mơ hồ (mặc định nên có) |
| **HyDE** | Sinh 1 văn bản giả định rồi embed nó để tìm doc thật giống | Query quá ngắn, ít ngữ cảnh |
| **Step-Back** | Hỏi câu tổng quát hơn để lấy ngữ cảnh rộng | Cần nền trước khi trả lời chi tiết |
| **Decomposition** | Tách câu hỏi phức tạp thành nhiều câu con | Query nhiều phần / nhiều điều kiện |
| **Semantic Routing** | Định tuyến query đến đúng store theo ngữ nghĩa | Nhiều vector store khác nhau |
| **Routing w/ Classifier** | Classifier quyết định route (FAQ vs Docs) | Nhiều loại dữ liệu rạch ròi |

**Tips:** dùng LLM sinh multi-query (3–5); **HyDE + Multi-Query** kết hợp mạnh nhất; **cache** query đã optimize để tiết kiệm chi phí.

---

## 4. [3] RETRIEVAL — lấy đúng dữ liệu, nhanh & chính xác

**Mục tiêu:** lấy đúng đoạn từ store.

| Kỹ thuật | Làm gì | Khi nào dùng |
|---|---|---|
| **Dense Retrieval** | Similarity theo embedding | Default cho hầu hết RAG |
| **Hybrid Search** | Keyword (BM25) + Vector | Cần cả semantic + khớp chính xác (mã sản phẩm, tên riêng, thuật ngữ) |
| **Metadata Filtering** | Lọc theo date/source/tag **trước** khi similarity | Dữ liệu có metadata rõ |
| **Multi-Vector** | Nhiều embedding / 1 doc (title, summary, full) | Doc dài, nhiều chủ đề |
| **ANN** | FAISS / Pinecone / Weaviate cho search nhanh | Dataset lớn (>100k vectors) |

**Tips:** **top-k 5–10** (cân precision ↔ recall); **score threshold 0.7–0.8** loại kết quả kém; keyword quan trọng → **luôn hybrid** (Dense đơn thuần hay miss mã/tên riêng).

---

## 5. [4] POST-RETRIEVAL — lọc & nén ngữ cảnh trước LLM

**Mục tiêu:** giữ đúng thứ cần, bỏ nhiễu, nén token.

| Kỹ thuật | Làm gì | Khi nào dùng |
|---|---|---|
| **Re-ranking (CrossEncoder)** | Chấm lại độ liên quan từng cặp (query, doc) | Cần chính xác cao, chấp nhận thêm latency |
| **Context Compression** | Nén ngữ cảnh, giữ câu score cao | Context dài, vượt token limit |
| **RAG-Fusion (RRF)** | Gộp nhiều kết quả retrieval → xếp hạng lại | Có nhiều nguồn / multi-query |
| **Diversity / Dedup** | Bỏ doc quá giống nhau | Kết quả trùng lặp nhiều |

**Tips:** re-rank rồi lấy **top-3** (chất > lượng); nén giữ **sentence score cao nhất**; RAG-Fusion dùng **Reciprocal Rank Fusion**. Đây là khâu **hay bị bỏ qua nhất** mà nâng chất lượng rõ rệt.

---

## 6. [5] LLM GENERATION — sinh câu trả lời

**Mục tiêu:** response cuối, đúng ngữ cảnh, không bịa.

| Kỹ thuật | Làm gì | Khi nào dùng |
|---|---|---|
| **Prompt Engineering** | System + context + query + format | Mọi trường hợp |
| **Few-Shot** | Thêm ví dụ để định hướng | Task cần format cụ thể |
| **Chain-of-Thought** | Suy nghĩ từng bước trước khi trả lời | Câu hỏi cần reasoning |
| **Citation & Attribution** | Bắt LLM trích dẫn source từ context | Cần độ tin cậy cao |
| **Fallback** | Không đủ context → "không biết" / search thêm | Chống hallucination |

**Tips:** system prompt neo chặt *"chỉ trả lời dựa trên context được cung cấp, không đủ thì nói không biết"*; **temperature 0.3–0.5** cho factual; luôn có **fallback** + **citation** để chống bịa.

---

## 7. Chẩn đoán theo triệu chứng — sửa đúng khâu (phần giá trị nhất)

Đang có hệ thống chạy nhưng kém? Map triệu chứng → khâu yếu → kỹ thuật, **không rebuild cả hệ thống**.

| Triệu chứng | Khâu yếu | Thử trước |
|---|---|---|
| Trả lời **bịa**, không có trong tài liệu | [5] Generation | Fallback + Citation + siết system prompt |
| Lấy được doc đúng nhưng **trả lời sai/lệch** | [5] Generation | CoT + Few-shot + hạ temperature |
| Doc đúng nằm trong top-k nhưng **không được LLM dùng** | [4] Post-retrieval | Re-rank (CrossEncoder) → top-3 |
| Retrieval **thiếu** doc đúng (không nằm trong top-k) | [3] Retrieval | Tăng top-k · Hybrid search · bỏ/nới threshold |
| Miss **mã/tên riêng/thuật ngữ** chính xác | [3] Retrieval | Hybrid (BM25 + vector) |
| Query **ngắn/mơ hồ** → kết quả linh tinh | [2] Query Opt | Multi-Query + HyDE |
| Query **nhiều điều kiện** → chỉ trúng 1 phần | [2] Query Opt | Decomposition |
| Đúng chunk nhưng **thiếu ngữ cảnh xung quanh** | [1] Indexing | Parent Document Retrieval · tăng overlap |
| Chunk **cắt giữa ý**, ngữ cảnh vỡ | [1] Indexing | Chunk lại theo cấu trúc · overlap 15–20% |
| Kết quả **trùng lặp** nhiều | [4] Post-retrieval | Diversity / dedup |
| Đúng nhưng **chậm/đắt** | [3]/[4] | Giảm top-k · cache query · nén context |

> Không chắc khâu nào? **Bật trace**: log query đã optimize, top-k doc + score, context gửi LLM, response. Nhìn trace là thấy khâu vỡ. Xem [[observability]] / [[logging-observability]].

---

## 8. Cách build/audit — bắt đầu tối giản, iterate

**Đừng nhồi hết kỹ thuật ngay.** Dựng baseline mỏng rồi thêm theo đo lường.

```
Baseline tối giản:
  [1] Chunk 512/overlap 15% + metadata
  [2] (chưa cần)  → query thẳng
  [3] Dense retrieval, top-k 5
  [4] (chưa cần)
  [5] Prompt + fallback + citation
      → ĐO baseline (§9)

Vòng lặp:
  1. Audit khâu yếu nhất (§7 + trace)
  2. Thử 1 kỹ thuật ở đúng khâu đó
  3. Đo & so baseline
  4. A/B, giữ cái thắng, kết hợp dần
      → lặp lại
```

Combo mạnh hay dùng khi cần nâng chất lượng: **Parent-doc (1) + Multi-Query (2) + Hybrid (3) + Re-rank (4) + Few-shot (5)**. Thêm **từng cái**, đo từng bước — không bật cùng lúc (không biết cái nào giúp).

---

## 9. Đo lường (bắt buộc — không đo = đoán mò)

| Metric | Đo gì |
|---|---|
| **Precision@k** | % doc trong top-k thực sự liên quan |
| **Recall** | % thông tin cần thiết được retrieval lấy ra |
| **Faithfulness** | Câu trả lời có bám context, không bịa (LLM-as-judge) |
| **Answer relevance** | Trả lời có đúng ý câu hỏi |
| **Latency** | Thời gian query → response (p95) |
| **Token cost** | Token in + out mỗi câu |

- Dựng **golden dataset** (câu hỏi + đáp án/rubric) từ query thật + case từng lỗi → so mọi thay đổi trên cùng bộ này.
- Tự động hoá gate trong CI + chặn regression → dùng [[ai-eval-pipeline]].
- Mỗi lần đổi kỹ thuật: đo lại **cùng bộ**, ghi kết quả để reference.

---

## 10. Anti-patterns

- **Đổ lỗi cho LLM** khi retrieval mới là khâu vỡ — chẩn đoán §7 trước khi đổi model.
- **Nhồi hết kỹ thuật cùng lúc** → không biết cái nào giúp, latency/cost tăng vô ích. Thêm từng cái, đo từng bước.
- **Không đo** rồi "cảm thấy tốt hơn" → luôn Precision/Recall/faithfulness trên golden set.
- **Chunk cắt cứng theo token** giữa ý/bảng/hàm → chunk theo cấu trúc, có overlap.
- **Dense-only khi cần khớp chính xác** (mã, tên riêng) → hybrid BM25 + vector.
- **Bỏ metadata lúc indexing** → mất filtering + citation về sau, phải re-index toàn bộ.
- **Bỏ re-rank** rồi nhồi top-k lớn vào LLM → nhiễu + tốn token. Re-rank → top-3.
- **Không có fallback/citation** → LLM bịa khi context thiếu.
- **Top-k quá lớn / threshold quá lỏng** → context loãng, LLM lạc. Cân precision ↔ recall.
- **Re-index thủ công không versioning** → không rollback được khi chunk strategy mới tệ hơn.
- **Over-engineer cho dataset nhỏ**: <vài nghìn doc, query rõ → Dense + prompt tốt là đủ, chưa cần ANN/multi-query.

---

## 11. Checklist trước khi ship

```
Indexing
- [ ] Chunk 256–512 + overlap 10–20%, chunk theo cấu trúc cho bảng/code
- [ ] Metadata (source/date/author/tag) gắn đủ cho mọi chunk
- [ ] Embedding model khớp domain + ngôn ngữ

Query / Retrieval
- [ ] Có xử lý query ngắn/mơ hồ (multi-query/HyDE) nếu user hỏi cụt
- [ ] Hybrid search nếu cần khớp mã/tên riêng
- [ ] top-k + score threshold đã tune, không lấy bừa

Post-retrieval / LLM
- [ ] Re-rank → top-3 nếu cần chính xác cao
- [ ] System prompt neo context + fallback "không biết"
- [ ] Citation nếu cần độ tin cậy

Đo lường
- [ ] Golden dataset có + đo Precision@k / Recall / faithfulness / latency / cost
- [ ] Baseline ghi lại; mỗi thay đổi đo trên cùng bộ; có trace để audit khâu vỡ
- [ ] (nếu prod) gate regression trong CI — /ai-eval-pipeline
```

---

## 12. Khi nào dùng /rag

- Xây RAG mới và muốn đúng ngay từ đầu (chunk/metadata/đo lường) thay vì chắp vá.
- Hệ thống RAG đang chạy nhưng trả lời sai/thiếu/bịa/chậm → §7 chẩn đoán đúng khâu.
- Chuẩn bị scale dữ liệu / thêm nguồn → cần routing, ANN, hybrid.
- **Không cần** nếu dataset nhỏ + query rõ + Dense retrieval + prompt tốt đã đủ — đừng over-engineer.
