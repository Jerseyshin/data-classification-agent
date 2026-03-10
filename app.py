from flask import Flask, render_template, request, jsonify, send_from_directory, session
from werkzeug.utils import secure_filename
import os
import uuid
from agent import DataClassificationAgent

app = Flask(__name__)
app.secret_key = os.urandom(24)  # 自动生成安全密钥

# 配置
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB限制

# 允许的文件类型
ALLOWED_EXTENSIONS = {'xlsx'}

# 存储所有用户的agent实例，key为session_id
user_agents = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_user_agent():
    """获取当前用户的agent实例"""
    session_id = session.get('session_id')
    if not session_id:
        session_id = str(uuid.uuid4())
        session['session_id'] = session_id
    return user_agents.get(session_id)

@app.route('/')
def index():
    # 确保每个用户有唯一的session_id
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
    return render_template('index.html')

@app.route('/config', methods=['POST'])
def set_config():
    """设置当前用户的Agent配置参数"""
    session_id = session['session_id']
    data = request.get_json()
    required_fields = ['model_name', 'model_temperature', 'analyze_prompt']

    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'message': f'缺少参数: {field}'})

    try:
        # 为当前用户创建独立的agent实例
        agent = DataClassificationAgent(
            model_name=data['model_name'],
            model_temperature=float(data['model_temperature']),
            analyze_prompt=data['analyze_prompt']
        )
        user_agents[session_id] = agent

        return jsonify({
            'success': True,
            'message': '配置设置成功，可以上传文件了'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'配置初始化失败: {str(e)}'})

@app.route('/upload', methods=['POST'])
def upload_file():
    agent = get_user_agent()
    if agent is None:
        return jsonify({'success': False, 'message': '请先填写模型配置参数'})

    agent.clear_logs()

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '没有选择文件'})

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'})

    if file and allowed_file(file.filename):
        # 为用户生成独立的文件名，避免冲突，保留原始扩展名
        user_prefix = session['session_id'][:8]
        # 提取原始文件扩展名
        ext = os.path.splitext(file.filename)[1].lower()
        # 生成安全的文件名，确保扩展名正确
        base_name = secure_filename(os.path.splitext(file.filename)[0]) or "data"
        filename = f"{user_prefix}_{base_name}{ext}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        # 读取文件
        success = agent.read_file(file_path)
        if success:
            return jsonify({
                'success': True,
                'message': '文件上传成功，点击开始处理',
                'filename': file.filename
            })
        else:
            return jsonify({
                'success': False,
                'message': '文件读取失败',
                'logs': agent.get_logs()
            })

    return jsonify({'success': False, 'message': '不支持的文件格式，仅支持xlsx文件'})

@app.route('/process', methods=['POST'])
def process_file():
    agent = get_user_agent()
    if agent is None:
        return jsonify({'success': False, 'message': '请先配置模型参数'})

    # 处理文件
    success = agent.invoke()

    if success:
        # 生成独立的输出文件名
        user_prefix = session['session_id'][:8]
        output_filename = f"{user_prefix}_processed_{uuid.uuid4().hex[:6]}.xlsx"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        # 写入文件
        write_success = agent.write_file(output_path)
        if write_success:
            return jsonify({
                'success': True,
                'message': '处理完成，可以下载结果了',
                'download_url': f'/download/{output_filename}',
                'logs': agent.get_logs()
            })

    return jsonify({
        'success': False,
        'message': '处理失败',
        'logs': agent.get_logs()
    })

@app.route('/logs', methods=['GET'])
def get_logs():
    agent = get_user_agent()
    if agent is None:
        return jsonify({'logs': []})
    return jsonify({'logs': agent.get_logs()})

@app.route('/download/<filename>', methods=['GET'])
def download_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
    print("服务启动成功！")
    print("本机访问：http://localhost:5000")
    print("局域网访问：http://<你的IP地址>:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
