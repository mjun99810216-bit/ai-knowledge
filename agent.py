import os
import json
from openai import OpenAI
from tools import check_order, create_ticket  # 导入刚才写好的两个工具函数

# 从 .env 读密钥（老手法）
for line in open(".env", encoding="utf-8"):
    if "=" in line:
        k, v = line.strip().split("=", 1)
        os.environ[k] = v

client = OpenAI(
    api_key=os.environ["SCNET_API_KEY"],
    base_url="https://api.scnet.cn/api/llm/v1",
)

# 工具说明书：告诉 AI 有哪些工具、干什么用、需要什么参数
tools = [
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

# 工具名到函数的对照表，AI 说调哪个，我们就执行哪个
functions = {"check_order": check_order, "create_ticket": create_ticket}

question = input("顾客问：")
messages = [
    {"role": "system", "content": "你是小店客服。需要查订单或建工单时，调用对应工具，不要编造订单状态。"},
    {"role": "user", "content": question},
]

# 第一次调用：把问题和工具说明书一起发给 AI
resp = client.chat.completions.create(model="GLM-5.3-Flash", messages=messages, tools=tools)
msg = resp.choices[0].message

if msg.tool_calls:  # AI 决定要用工具
    messages.append(msg)  # 把 AI 的调用请求记进对话
    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)  # AI 填的参数是 JSON 文字，转成字典
        print(f"[调用工具] {call.function.name} 参数：{args}")
        result = functions[call.function.name](**args)  # 真正执行我们的函数
        print(f"[工具结果] {result}")
        # 把执行结果发回给 AI，tool_call_id 对应它刚才的请求
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    # 第二次调用：AI 看到工具结果，组织成最终回答
    resp2 = client.chat.completions.create(model="GLM-5.3-Flash", messages=messages)
    print(resp2.choices[0].message.content)
else:  # 不需要工具，AI 直接回答
    print(msg.content)
    