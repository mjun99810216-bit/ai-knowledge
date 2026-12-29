import os
from flask import Flask, request, jsonify, send_from_directory  # 多导入一个发文件的工具  # Flask 做后端，request 收网页发来的数据，jsonify 把回答打包成 JSON 送回去
from openai import OpenAI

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
@app.route("/api/ask", methods=["POST"])  # 网页用 POST 把问题发到这个地址
def ask():
    question = request.get_json()["question"]  # 取出网页发来的问题
    chunks = load_chunks()
    chunks.sort(key=lambda c: score(question, c["text"]), reverse=True)  # 按相关度从高到低排
    top = chunks[:2]  # 只取最相关的两段
    if score(question, top[0]["text"]) == 0:
        return jsonify({"answer": "资料里没有相关内容。", "sources": []})  # 没命中就不调 AI，防瞎编
    context = "\n\n".join(c["text"] for c in top)  # 把两段资料拼成给 AI 看的上下文
    resp = client.chat.completions.create(
        model="GLM-5.3-Flash",
        messages=[
            {"role": "system", "content": "你是小店客服，只能根据下面提供的资料回答。资料里没有的，就说资料里没有，不要编造。"},
            {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"},
        ],
    )
    answer = resp.choices[0].message.content  # 取出 AI 的回答文字
    sources = list({c["source"] for c in top})  # 这次用到的出处文件名，去重
    return jsonify({"answer": answer, "sources": sources})

if __name__ == "__main__":
    app.run(debug=True)  # 启动后端，默认地址 http://127.0.0.1:5000