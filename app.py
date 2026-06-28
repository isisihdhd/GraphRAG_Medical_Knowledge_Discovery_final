import os
import subprocess
import sys
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder='.')

def is_quota_error(text: str) -> bool:
    if not text:
        return False
    lowered = text.lower()
    patterns = [
        "insufficient_quota",
        "exceeded your current quota",
        "token-limit",
        "error code: 429",
        "rate limit",
    ]
    return any(p in lowered for p in patterns)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/output/<path:path>')
def serve_output(path):
    return send_from_directory('output', path)

@app.route('/api/query', methods=['POST'])
def query():
    data = request.json
    if not data or 'query' not in data:
        return jsonify({"error": "缺少查询参数"}), 400
    
    query_text = data['query']
    method = data.get('method', 'global') # 默认使用 global search
    
    try:
        root_dir = os.path.dirname(os.path.abspath(__file__))
        # 直接调用 GraphRAG 原生 CLI 查询命令
        # 确保运行该脚本的 Python 环境中已经安装了 graphrag
        cmd = [
            sys.executable, "-m", "graphrag", "query",
            "--root", root_dir,
            "--method", method,
            "--query", query_text
        ]
        
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        # 核心修复：强制 LiteLLM 丢弃大模型 API 不支持的参数（解决阿里 DashScope 不支持 encoding_format='base64' 的问题）
        env["LITELLM_DROP_PARAMS"] = "True"
        # 修复阿里百炼 text-embedding-v4 的严苛参数校验问题
        env["OPENAI_EMBEDDING_ENCODING_FORMAT"] = "float"
        
        print(f"正在执行查询: {' '.join(cmd)}")
        process = subprocess.run(
            cmd, 
            capture_output=True,
            env=env
        )
        
        try:
            stdout_text = process.stdout.decode('utf-8')
        except UnicodeDecodeError:
            stdout_text = process.stdout.decode('gbk', errors='replace')
            
        try:
            stderr_text = process.stderr.decode('utf-8')
        except UnicodeDecodeError:
            stderr_text = process.stderr.decode('gbk', errors='replace')

        if process.returncode != 0:
            error_msg = stderr_text if stderr_text else stdout_text
            print(f"查询失败, return code: {process.returncode}")
            print(f"STDOUT: {stdout_text}")
            print(f"STDERR: {stderr_text}")
            if is_quota_error(error_msg):
                return jsonify({
                    "error": "模型额度不足或已触发配额限制",
                    "details": error_msg,
                    "code": "insufficient_quota",
                }), 429
            return jsonify({
                "error": "查询执行失败",
                "details": error_msg
            }), 500
            
        output = stdout_text.strip()
        if not output:
            return jsonify({
                "error": "查询未返回内容",
                "details": stderr_text.strip() or "GraphRAG 未输出结果（stdout 为空）",
                "code": "empty_output",
            }), 500
        
        # 简单清理一下输出（如果有必要），通常 CLI 结果直接返回即可
        return jsonify({"result": output})
        
    except Exception as e:
        print(f"服务器异常: {str(e)}")
        return jsonify({"error": f"服务器异常: {str(e)}"}), 500

if __name__ == '__main__':
    print("=====================================================")
    print("GraphRAG 可视化与问答服务已启动")
    print("请在浏览器访问: http://localhost:5000")
    print("=====================================================")
    app.run(host='0.0.0.0', port=5000, debug=True)
