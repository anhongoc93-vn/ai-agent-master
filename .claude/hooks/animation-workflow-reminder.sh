#!/usr/bin/env bash
# UserPromptSubmit hook: nhắc quy trình animation workflow khi prompt liên quan animation/motion.
# Non-blocking: không match -> im lặng exit 0, không thêm context, không chặn prompt.

input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // empty')

if printf '%s' "$prompt" | grep -qiE 'animation|motion|transition|animate|spring|gesture|hover|fade|slide|keyframe|easing|hiệu ứng|chuyển động'; then
  reminder='Prompt liên quan animation/motion. Theo thứ tự workflow dùng skill trong .claude/skills/animation/: 1) Thiết kế — apple-design hoặc emil-design-eng để định hình hướng thiết kế motion. 2) Gọi tên — animation-vocabulary nếu cần xác định đúng thuật ngữ hiệu ứng. 3) Review PR — review-animations để chấm code animation vừa sửa/viết theo chuẩn khắt khe trước khi coi là xong. 4) Lên roadmap cải tổ — improve-animations khi cần audit toàn bộ codebase và lập kế hoạch cải thiện, không phải review 1 diff.'
  jq -n --arg ctx "$reminder" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $ctx}}'
fi

exit 0
