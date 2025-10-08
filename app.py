require('dotenv').config();
const express = require('express');
const axios = require('axios');
const cors = require('cors');
const rateLimit = require('express-rate-limit');

const app = express();
app.use(cors());
app.use(express.json({ limit: '20kb' })); // limit small requests

// Basic rate limit to prevent abuse
const limiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  max: 30, // max 30 requests per IP per minute
  standardHeaders: true,
  legacyHeaders: false,
});
app.use(limiter);

const OPENAI_KEY = process.env.OPENAI_API_KEY;
if (!OPENAI_KEY) {
  console.error("Missing OPENAI_API_KEY in environment");
  process.exit(1);
}

// Safety: minimal validation
function validateInput(text) {
  if (!text || typeof text !== 'string') return false;
  if (text.length > 1000) return false; // avoid huge prompts
  return true;
}

// Compose the system/user prompt to ask the model to extract equations and solve step-by-step
function buildPrompt(userText) {
  return [
    { role: "system", content:
      "Bạn là Trợ lý Toán 10A1 — chuyên giải hệ phương trình tuyến tính 2 ẩn (ax + by = c)." +
      " Khi nhận đầu vào, hãy: 1) tách ra hai phương trình (nếu người dùng nhập tự nhiên), " +
      "2) kiểm tra định dạng, 3) nếu là hệ tuyến tính 2 ẩn thì giải bằng Cramer, " +
      "4) trình bày lời giải **chi tiết từng bước** (ghi rõ các định thức D, Dx, Dy, việc rút gọn nếu có) " +
      "và 5) trả về phần 'result' ngắn gọn ở cuối (x = ..., y = ...)." },
    { role: "user", content:
      "Người dùng hỏi: `" + userText + "`\n\n" +
      "Hãy thực hiện các bước như mô tả. Nếu không tìm thấy 2 phương trình tuyến tính, yêu cầu người dùng nhập lại theo dạng 'ax + by = c và a2x + b2y = c2' hoặc mỗi phương trình trên 1 dòng." }
  ];
}

app.post('/api/solve', async (req, res) => {
  try {
    const { text } = req.body;
    if (!validateInput(text)) {
      return res.status(400).json({ error: "Invalid input" });
    }

    // Build prompt and call OpenAI
    const promptMessages = buildPrompt(text);

    // Call OpenAI Chat Completions (example uses v1/chat/completions)
    const resp = await axios.post('https://api.openai.com/v1/chat/completions', {
      model: "gpt-4o-mini", // bạn có thể thay model tùy tài khoản (vd: gpt-4o, gpt-3.5-turbo). Điều chỉnh theo quota.
      messages: promptMessages,
      temperature: 0.0,
      max_tokens: 800
    }, {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${OPENAI_KEY}`
      },
      timeout: 20000
    });

    const assistantText = resp.data.choices?.[0]?.message?.content || "Không nhận được phản hồi từ model.";

    // Return assistantText raw. Frontend sẽ hiển thị.
    return res.json({ ok: true, answer: assistantText });

  } catch (err) {
    console.error(err?.response?.data || err.message || err);
    return res.status(500).json({ error: "Server error when calling OpenAI" });
  }
});

// Health check
app.get('/', (req, res) => res.send('Trợ lý Toán 10A1 backend is up'));

const port = process.env.PORT || 3000;
app.listen(port, () => console.log(`Server listening on ${port}`));
