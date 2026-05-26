from langchain_community.chat_models import ChatOpenAI
import os


class DeepSeekChatModel(ChatOpenAI):
    """DeepSeek聊天模型"""
    
    def __init__(
        self,
        api_key: str = None,
        api_base: str = None,
        model: str = "deepseek-chat",
        **kwargs
    ):
        # 设置默认的API基础URL
        api_base = api_base or "https://api.deepseek.com/v1"
        
        # 获取API密钥（优先级：参数 > 环境变量 > kwargs中的api_key）
        api_key = api_key or os.getenv("DEEPSEEK_API_KEY") or kwargs.pop('api_key', None)
        if not api_key:
            raise ValueError(
                "DeepSeek API key is required. Set it via:\n"
                "1. DEEPSEEK_API_KEY environment variable\n"
                "2. api_key parameter in LLM_PROVIDERS config (config/settings.py)\n"
                "3. api_key parameter when creating the service"
            )
        
        # 设置为OpenAI格式的API密钥
        os.environ["OPENAI_API_KEY"] = api_key
        
        super().__init__(
            model_name=model,
            openai_api_base=api_base,
            **kwargs
        )