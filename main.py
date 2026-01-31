import sys
import argparse
import time
from pathlib import Path
from pydantic import BaseModel, Field
from google import genai
from google.genai.errors import ClientError
from rich.console import Console
from rich.table import Table

# Initialize
client = genai.Client()
console = Console()

class FileSummary(BaseModel):
    filename: str
    purpose: str
    security_risk: str

class DirectoryReport(BaseModel):
    files: list[FileSummary]
    project_overview: str

def get_directory_context(target_dir, file_limit=5, max_chars_per_file=5000):
    """
    Points to a directory, reads the first X files, and returns context.
    Limits file content to prevent token exhaustion.
    """
    path = Path(target_dir)
    if not path.is_dir():
        console.print(f"[bold red]Error:[/] {target_dir} is not a valid directory.")
        sys.exit(1)

    context = ""
    # Specifically looking for code files (you can add .cpp, .js, etc.)
    files = list(path.glob("*.py"))[:file_limit] 
    
    for f_path in files:
        try:
            content = f_path.read_text(encoding='utf-8')
            # Truncate large files to avoid token limits
            if len(content) > max_chars_per_file:
                content = content[:max_chars_per_file] + "\n... (truncated)"
            context += f"\nFILE: {f_path.name}\n{content}\n"
        except Exception as e:
            console.print(f"[yellow]Skipping {f_path.name}:[/] {e}")
            
    return context, [f.name for f in files]

def main():
    # 1. Setup Argument Parsing
    parser = argparse.ArgumentParser(description="Gemini Directory Agent")
    parser.add_argument("path", help="The directory path to analyze")
    parser.add_argument(
        "--file-limit",
        type=int,
        default=5,
        help="Maximum number of files to analyze (default: 5)"
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=5000,
        help="Maximum characters per file (default: 5000)"
    )
    args = parser.parse_args()

    # 2. Read the directory
    console.print(f"[bold blue]Scanning directory:[/] {args.path}...")
    console.print(f"[dim]File limit: {args.file_limit}, Max chars per file: {args.max_chars}[/]")
    context, filenames = get_directory_context(args.path, args.file_limit, args.max_chars)

    if not context:
        console.print("[red]No readable files found.[/]")
        return

    # 3. Call Gemini with retry logic
    max_retries = 3
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                config={
                    "response_mime_type": "application/json",
                    "response_schema": DirectoryReport,
                },
                contents=f"Analyze these files: {context}"
            )
            break
        except ClientError as e:
            # Check if it's a quota error (429 RESOURCE_EXHAUSTED)
            error_message = str(e)
            if "429" in error_message and "RESOURCE_EXHAUSTED" in error_message:
                retry_count += 1
                if retry_count >= max_retries:
                    console.print(f"[bold red]Error:[/] API quota exhausted.")
                    console.print(f"[yellow]Details:[/] {error_message}")
                    console.print("\n[bold]Solutions:[/]")
                    console.print("  1. Wait for quota to reset (check: https://ai.dev/rate-limit)")
                    console.print("  2. Reduce file_limit or max_chars_per_file")
                    console.print("  3. Upgrade your API plan")
                    sys.exit(1)
                
                # Extract retry delay from error if available
                wait_time = 60 * retry_count  # Exponential backoff
                console.print(f"[yellow]Quota exceeded. Retrying in {wait_time}s... (attempt {retry_count}/{max_retries})[/]")
                time.sleep(wait_time)
            else:
                raise

    # 4. Parse and Display
    report = DirectoryReport.model_validate_json(response.text)
    
    table = Table(title=f"Analysis of {args.path}")
    table.add_column("File", style="cyan")
    table.add_column("Purpose", style="white")
    table.add_column("Risk", style="red")

    for f in report.files:
        table.add_row(f.filename, f.purpose, f.security_risk)

    console.print(table)
    console.print(f"\n[bold green]Overview:[/] {report.project_overview}")

    # 5. Display Token Usage
    if response.usage_metadata:
        token_table = Table(title="Token Usage")
        token_table.add_column("Category", style="magenta")
        token_table.add_column("Count", style="yellow")
        
        token_table.add_row("Prompt Tokens", str(response.usage_metadata.prompt_token_count))
        token_table.add_row("Completion Tokens", str(response.usage_metadata.candidates_token_count))
        token_table.add_row("Total Tokens", str(response.usage_metadata.total_token_count))
        
        console.print(token_table)

if __name__ == "__main__":
    main()