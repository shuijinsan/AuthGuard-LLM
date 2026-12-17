from pathlib import Path
from llm_detector import detect_code
from flask import Flask, render_template, request

from profile_loader import profile_ids
from feature_extractor import extract_features


import secrets
from payment_review import bp

app = Flask(__name__)
app.secret_key = secrets.token_bytes(32)
app.register_blueprint(bp)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 整个上传请求最大 1 MiB


@app.route("/", methods=["GET", "POST"])
def index():
    profiles = list(profile_ids())
    mode = request.form.get("mode", "invariant")
    profile = request.form.get("profile", "challenge_response")
    uploaded = None
    detection = None
    error = None

    if request.method == "POST":
        source = request.files.get("source")

        if mode not in ("baseline", "invariant") or profile not in profiles:
            error = "请选择有效的检测模式和安全场景。"
        elif source is None or not source.filename:
            error = "请选择要上传的 Python 源码文件。"
        elif Path(source.filename).suffix.lower() != ".py":
            error = "当前支持 .py 文件，请重新选择。"
        else:
            data = source.read()
            try:
                code = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                error = "文件编码无法识别，请将源码保存为 UTF-8 后重新上传。"
            else:
                if not code.strip():
                    error = "文件内容为空，请选择包含源码的文件。"
                else:
                    try:
                        features = extract_features(code)
                    except SyntaxError as exc:
                        error = f"源码第 {exc.lineno} 行存在语法错误：{exc.msg}"
                    else:
                        uploaded = {
                            "name": Path(source.filename).name,
                            "lines": len(code.splitlines()),
                            "size": len(data),
                            "features": features,
                        }
                        if request.form.get("action") == "detect":
                            try:
                                detection = detect_code(
                                    code,
                                    mode=mode,
                                    profile=profile,
                                    features=features,
                                )
                            except RuntimeError as exc:
                                error = str(exc)
                            except (ValueError, ImportError) as exc:
                                error = f"检测未完成：{exc}"
                            except Exception:
                                app.logger.exception("Model detection failed")
                                error = "模型服务调用失败，请查看终端中的错误类型。"

    return render_template(
        "index.html", profiles=profiles, mode=mode, profile=profile,
        uploaded=uploaded, detection=detection, error=error,
    ), 400 if error else 200


@app.errorhandler(413)
def upload_too_large(_error):
    return render_template(
        "index.html", profiles=list(profile_ids()), mode="invariant",
        profile="challenge_response", uploaded=None, detection=None,
        error="上传请求超过 1 MiB，请选择较小的源码文件。",
    ), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001)
