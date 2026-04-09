from openai import OpenAI
from aip import AipOcr
import json

# --- 配置区 (请替换为你的真实 Key，确保无空格和中文) ---
BAIDU_CONF = {
    'appId': '122779227', 
    'apiKey': '9qUlfz97tBvCNhF1D32Gtop3', 
    'secretKey': 'bpCp239yvbkUP0wVFV5XEQcnONLVP1U7'
}
DEEPSEEK_CONF = {
    'api_key': 'sk-2d76f3dd8c9f4ee0918484ffd4c60221',
    'base_url': 'https://api.deepseek.com'
}

# 初始化客户端
ocr_client = AipOcr(BAIDU_CONF['appId'], BAIDU_CONF['apiKey'], BAIDU_CONF['secretKey'])
ds_client = OpenAI(api_key=DEEPSEEK_CONF['api_key'], base_url=DEEPSEEK_CONF['base_url'])

def process_paper(image_path):
    # 1. OCR 识别
    with open(image_path, 'rb') as f:
        img_data = f.read()
    
    ocr_res = ocr_client.handwriting(img_data)
    # 提取所有文字行
    lines = [line['words'] for line in ocr_res.get('words_result', [])]
    ocr_text = "\n".join(lines)

    if not ocr_text.strip():
        raise Exception("OCR 未能识别出有效文字，请确保图片清晰且包含手写体。")

    # 2. DeepSeek 逻辑批改
    prompt = f"""
    你是一个专业的老师，负责批改学生的试卷。
    以下是 OCR 识别出的文字内容：
    ---
    {ocr_text}
    ---
    任务：
    1. 识别出所有的题目、学生答案、标准答案。
    2. 判断正误，给出详细解析（analysis）、知识点（kp）和鼓励性评语（comment）。
    3. 严格按 JSON 格式输出列表。

    字段要求（严格一致）：
    [
      {{"no": 1, "content": "题目", "user_ans": "学生答案", "status": "正确", "kp": "知识点", "analysis": "解析", "comment": "评语"}}
    ]
    """

    response = ds_client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "你是一个只会输出 JSON 的试卷批改助手。"},
            {"role": "user", "content": prompt}
        ],
        response_format={'type': 'json_object'}
    )

    result_json = json.loads(response.choices[0].message.content)
    # 兼容处理：确保返回的是列表
    if isinstance(result_json, dict):
        for key in result_json:
            if isinstance(result_json[key], list):
                return result_json[key]
    return result_json