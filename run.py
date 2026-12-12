from backend.app import create_app
from backend.utils.logger import get_logger

logger = get_logger("run")
app = create_app()

if __name__ == "__main__":
    logger.info("Starting AI-Based Code Comment Generator Server on http://127.0.0.1:5000 ...")
    app.run(host="127.0.0.1", port=5000, debug=False)
