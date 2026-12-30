import os
import json  # 解析 AI 传来的工具参数
from flask import Flask, request, jsonify, send_from_directory
from openai import OpenAI
from tools import check_order, create_ticket  # 导入查订单、建工单两个工具

app = Flask(__name__)

# 从 .env 读密钥（和 test_ai.py 里一样的手法）
for line in open(".env", encoding="utf-8"):
    if "=" in line:
        k, v = line.strip().split("=", 1)
        os.environ[k] = v

client = OpenAI(
    api_key=os.environ["SCNET_API_KEY"],          # 通用 Key，只在后端用，网页看不到
    base_url="https://api.scnet.cn/api/llm/v1",   # SCNet 接口地址
)

def load_chunks():
    # 读 docs 文件夹里的资料，按空行切成段落，每段记下出处文件名
    chunks = []
    for name in os.listdir("docs"):
        if name.endswith((".txt", ".md")):
            text = open(os.path.join("docs", name), encoding="utf-8").read()
            for part in text.split("\n\n"):
                part = part.strip()
                if part:
                    chunks.append({"source": name, "text": part})
    return chunks

def score(question, text):
    # 把问题拆成两字片段，数一数在段落里出现几次，越多越相关
    hits = 0
    for i in range(len(question) - 1):
        if question[i:i+2] in text:
            hits += 1
    return hits

@app.route("/")  # 打开首页地址时，把 index.html 页面发给浏览器
def index():
    return send_from_directory(".", "index.html")
# 工具说明书：和 agent.py 里一样，告诉 AI 有哪些工具可用
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_order",
            "description": "查询订单状态，顾客问订单到哪了、发货没有时使用",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string", "description": "订单号，如 A1001"}},
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "创建退换货或售后工单，顾客要退货、换货、报修时使用",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "订单号，如 A1001"},
                    "reason": {"type": "string", "description": "退换货或售后原因"},
                },
                "required": ["order_id", "reason"],
            },
        },
    },
]
FUNCTIONS = {"check_order": check_order, "create_ticket": create_ticket}

@app.route("/api/ask", methods=["POST"])
def ask():
    question = request.get_json()["question"]
    chunks = load_chunks()
    chunks.sort(key=lambda c: score(question, c["text"]), reverse=True)
    top = chunks[:2]
    hit = score(question, top[0]["text"]) > 0  # 资料里有没有相关内容
    context = "\n\n".join(c["text"] for c in top) if hit else "无"
    messages = [
        {"role": "system", "content": "你是小店客服。政策类问题只能根据提供的资料回答，资料里没有就说没有，不要编造。查订单、建工单时调用对应工具，不要编造订单状态。"},
        {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"},
    ]
    # 第一次调用：资料和工具说明书一起给 AI，它自己决定查资料还是用工具
    resp = client.chat.completions.create(model="GLM-5.3-Flash", messages=messages, tools=TOOLS)
    msg = resp.choices[0].message
    if msg.tool_calls:  # AI 决定用工具
        messages.append(msg)
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments)
            result = FUNCTIONS[call.function.name](**args)  # 执行工具
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        resp2 = client.chat.completions.create(model="GLM-5.3-Flash", messages=messages)
        return jsonify({"answer": resp2.choices[0].message.content, "sources": []})
    if not hit:  # 没用工具、资料里也没有，就明确说没有，防瞎编
        return jsonify({"answer": "资料里没有相关内容。", "sources": []})
    sources = list({c["source"] for c in top})
    return jsonify({"answer": msg.content, "sources": sources})
if __name__ == "__main__":
    app.run(debug=True)  # 启动后端，默认地址 http://127.0.0.1:5000
    