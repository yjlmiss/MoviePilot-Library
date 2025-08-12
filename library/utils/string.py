import re


class StringUtils:
    @staticmethod
    def clear(text: str) -> str:
        if not text:
            return ""
        return re.sub(r"[^\w\u4e00-\u9fff]+", "", text)

    @staticmethod
    def is_chinese(text: str) -> bool:
        if not text:
            return False
        return re.search(r"[\u4e00-\u9fff]", text) is not None

