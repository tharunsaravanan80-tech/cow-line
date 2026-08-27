$ErrorActionPreference = 'Stop'

if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonCommand = 'py'
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCommand = 'python'
} else {
    throw 'Python 3.10+ was not found. Install it from https://www.python.org/downloads/ and run this script again.'
}

& $pythonCommand -m pip install -r requirements.txt
& $pythonCommand -m uvicorn app:app --reload --port 8000
