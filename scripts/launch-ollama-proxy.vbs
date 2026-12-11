' Скрытый запуск прокси-моста между opencode и Ollama (без окна консоли).
' Вызывается задачей планировщика NMA-OllamaFastProxy при входе в Windows.
CreateObject("Wscript.Shell").Run """C:\Program Files\nodejs\node.exe"" ""C:\Users\marcenuk\Desktop\Новый проект\scripts\ollama-fast-proxy.mjs""", 0, False
