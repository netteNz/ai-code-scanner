# Gemini Directory Analyzer

A Python tool that uses Google's Gemini AI to analyze directory contents and provide insights about code files, their purposes, and potential security risks.

## Features

- Scans directories for Python files
- Analyzes code using Gemini 2.0 Flash model
- Provides structured output with file summaries and security assessments
- Automatic retry logic for API quota limits
- Token usage tracking

## Requirements

- Python 3.10+
- Google Gemini API key

## Installation

1. Clone the repository:
```bash
git clone <your-repo-url>
cd coding-agent
```

2. Install dependencies:
```bash
pip install google-genai pydantic rich
```

3. Set up your Gemini API key:
```bash
export GOOGLE_API_KEY='your-api-key-here'
```

## Usage

Basic usage:
```bash
python main.py /path/to/directory
```

With options:
```bash
python main.py /path/to/directory --file-limit 10 --max-chars 10000
```

### Arguments

- `path`: Directory path to analyze (required)
- `--file-limit`: Maximum number of files to analyze (default: 5)
- `--max-chars`: Maximum characters per file (default: 5000)

## Example Output

The tool provides:
- Table of analyzed files with their purposes
- Security risk assessments
- Project overview
- Token usage statistics

## License

MIT
