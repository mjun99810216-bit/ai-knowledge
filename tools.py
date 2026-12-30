import json
import os
import datetime

def check_order(order_id):
    # 查订单：读 orders.json，按订单号找，找不到就明确说没有
    with open("orders.json", encoding="utf-8") as f:
        orders = json.load(f)
    order = orders.get(order_id)  # 用订单号当钥匙取订单，取不到返回 None
    if order is None:
        return f"没有找到订单 {order_id}"
    return f"订单 {order_id}：{order['商品']}，状态：{order['状态']}，预计送达：{order['预计送达']}"

def create_ticket(order_id, reason):
    # 建工单：把退换货诉求记到 tickets.json，生成工单号
    tickets = []
    if os.path.exists("tickets.json"):  # 已有工单文件就先读出来，别覆盖旧的
        with open("tickets.json", encoding="utf-8") as f:
            tickets = json.load(f)
    ticket = {
        "工单号": f"T{len(tickets) + 1:04d}",  # 按顺序编号，如 T0001
        "订单号": order_id,
        "原因": reason,
        "时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "状态": "待处理",
    }
    tickets.append(ticket)
    with open("tickets.json", "w", encoding="utf-8") as f:
        json.dump(tickets, f, ensure_ascii=False, indent=2)  # ensure_ascii=False 让中文正常显示
    return f"工单已创建，工单号 {ticket['工单号']}，订单 {order_id}，原因：{reason}，状态：待处理"

