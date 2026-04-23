# Folder Processing Feature Design

## Overview

Add a `--folder` command-line argument that allows processing all supported audio files within a directory using the same parameters (multiplier, threshold, min-silence-duration, overlap).

## Requirements Summary

- `--input` and `--folder` are **mutually exclusive**
- Scan **top-level** directory only (no recursion into subdirectories)
- Output files use `_pauses` suffix, same directory as input
- On per-file failure, **skip and continue** with remaining files
- Provide a **batch summary report** at the end

## Changes by File

### 1. [`cli.py`](../cli.py)

#### 1.1 Argument Changes

**Current behavior:**
- `--input` / `-i` is `required=True`

**New behavior:**
- Make `--input` optional (`required=False`)
- Add `--folder` / `-f` argument (also optional)
- Implement mutual exclusivity validation in `_validate_arguments()`

**New argument:**
```python
parser.add_argument(
    "-f",
    "--folder",
    dest="folder",
    default=None,
    help="Path to a folder containing audio files to process (mutually exclusive with --input)",
)
```

**Mutual exclusivity validation:**
```python
# In _validate_arguments():
if args.input_file and args.folder:
    print("Error: Cannot specify both --input and --folder", file=sys.stderr)
    sys.exit(1)

if not args.input_file and not args.folder:
    print("Error: Must specify either --input or --folder", file=sys.stderr)
    sys.exit(1)
```

#### 1.2 Folder Validation

New validation in `_validate_arguments()` when `--folder` is provided:
- Check folder exists (use existing `check_directory_writable()` or create new `validate_folder()`)
- Check folder contains at least one supported audio file
- Return error if no audio files found

#### 1.3 Help Text Updates

Add example to `epilog`:
```
# Process all audio files in a folder
python main.py -f ./recordings -m 3.0 -t -35.0
```

---

### 2. [`utils.py`](../utils.py)

#### 2.1 New Helper Function: `get_audio_files()`

```python
def get_audio_files(folder_path: str) -> list[str]:
    """
    Get a sorted list of supported audio files in the given directory.
    
    Only scans top-level (no recursion).
    Returns list of full file paths sorted alphabetically.
    
    Args:
        folder_path: Path to the directory to scan.
    
    Returns:
        List of absolute file paths to audio files.
    """
    folder = Path(folder_path)
    audio_files = []
    
    for file_path in folder.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            audio_files.append(str(file_path))
    
    return sorted(audio_files)
```

#### 2.2 New Helper Function: `validate_folder()`

```python
def validate_folder(folder_path: str) -> tuple[bool, str]:
    """
    Validate that the folder exists and contains supported audio files.
    
    Args:
        folder_path: Path to the folder to validate.
    
    Returns:
        Tuple of (is_valid, error_message).
    """
    path = Path(folder_path)
    
    if not path.exists():
        return False, f"Folder not found: {folder_path}"
    
    if not path.is_dir():
        return False, f"Not a folder: {folder_path}"
    
    audio_files = get_audio_files(str(path))
    if not audio_files:
        supported = ", ".join(SUPPORTED_EXTENSIONS.keys())
        return False, (
            f"No supported audio files found in folder.\n"
            f"Supported formats: {supported}"
        )
    
    return True, ""
```

---

### 3. [`main.py`](../main.py)

#### 3.1 Folder Processing Mode

The `main()` function will be restructured to support two modes:
1. **Single file mode** (existing behavior)
2. **Folder mode** (new behavior)

**Flow diagram:**

```mermaid
flowchart TD
    A[Parse arguments] --> B{folder mode?}
    B -->|No| C[Process single file]
    B -->|Yes| D[Validate folder]
    D --> E{validation passed?}
    E -->|No| F[Exit with error]
    E -->|Yes| G[Get list of audio files]
    G --> H[Initialize batch counters]
    H --> I{files remaining?}
    I -->|No| J[Print batch summary]
    I -->|Yes| K[Process next file]
    K --> L{processing succeeded?}
    L -->|Yes| M[Increment success counter]
    L -->|No| N[Increment failure counter]
    M --> O{more files?}
    N --> O
    O --> I
```

#### 3.2 New Functions

**`process_folder(args, audio_files)`**

```python
def process_folder(args, audio_files):
    """
    Process all audio files in a folder with the same parameters.
    
    Args:
        args: Parsed arguments namespace.
        audio_files: List of audio file paths to process.
    
    Returns:
        Tuple of (success_count, failure_count, results_list).
    """
    print("=" * 50)
    print("  Folder Processing Mode")
    print("=" * 50)
    print(f"  Folder:     {args.folder}")
    print(f"  Files:      {len(audio_files)}")
    print(f"  Multiplier: {args.multiplier}x")
    print(f"  Threshold:  {args.threshold_db} dBFS")
    print(f"  Min silence: {args.min_silence_duration} ms")
    print(f"  Overlap:    {args.overlap_ms} ms")
    print(f"  Total files: {len(audio_files)}")
    print()
    
    success_count = 0
    failure_count = 0
    results = []
    
    for i, file_path in enumerate(audio_files, 1):
        print(f"[{i}/{len(audio_files)}] Processing: {file_path}")
        print("-" * 50)
        
        try:
            # Generate output path (same directory, _pauses suffix)
            output_path = generate_default_output(file_path)
            
            # Process the file (reuse single file logic)
            result = process_single_file(args, file_path, output_path)
            results.append({
                "input": file_path,
                "output": output_path,
                "status": "success",
                "result": result,
            })
            success_count += 1
            print()
            
        except Exception as e:
            print(f"  ERROR: {e}", file=sys.stderr)
            results.append({
                "input": file_path,
                "output": None,
                "status": "failed",
                "error": str(e),
            })
            failure_count += 1
            print()
    
    # Print batch summary
    print_batch_summary(results, success_count, failure_count)
    
    return success_count, failure_count, results
```

**`process_single_file(args, input_path, output_path)`**

This function encapsulates the single-file processing logic currently in `main()` so it can be reused:

```python
def process_single_file(args, input_path, output_path):
    """
    Process a single audio file with the given arguments.
    
    This is a extracted helper from main() to enable reuse in folder mode.
    
    Args:
        args: Parsed arguments namespace.
        input_path: Path to the input audio file.
        output_path: Path to the output audio file.
    
    Returns:
        Dictionary with processing results.
    """
    # Step 1: Load audio
    audio_segment = load_audio(input_path)
    
    # Step 2: Detect silence
    silence_stats = analyze_silence(
        audio_segment,
        threshold_db=args.threshold_db,
        min_duration=args.min_silence_duration,
    )
    
    # Handle no silence case
    if silence_stats.silence_count == 0:
        save_audio(audio_segment, output_path)
        return {
            "original_duration": len(audio_segment),
            "extended_duration": len(audio_segment),
            "silence_count": 0,
            "status": "no_silence",
        }
    
    # Step 3: Extend silence
    extended_audio = extend_silence(
        audio_segment,
        silence_stats.ranges,
        args.multiplier,
        overlap_ms=args.overlap_ms,
    )
    
    # Step 4: Save output
    save_audio(extended_audio, output_path)
    
    # Analyze extended silence
    silence_stats_extended = analyze_silence(
        extended_audio,
        threshold_db=args.threshold_db,
        min_duration=args.min_silence_duration,
    )
    
    return {
        "original_duration": len(audio_segment),
        "extended_duration": len(extended_audio),
        "silence_count": silence_stats.silence_count,
        "original_silence_ms": silence_stats.total_silence_ms,
        "extended_silence_ms": silence_stats_extended.total_silence_ms,
        "status": "success",
    }
```

**`print_batch_summary(results, success_count, failure_count)`**

```python
def print_batch_summary(results, success_count, failure_count):
    """
    Print a summary of the batch processing run.
    
    Args:
        results: List of per-file result dictionaries.
        success_count: Number of successfully processed files.
        failure_count: Number of failed files.
    """
    print()
    print("=" * 50)
    print("=== Batch Processing Summary ===")
    print("=" * 50)
    print(f"  Total files:  {len(results)}")
    print(f"  Successful:   {success_count}")
    print(f"  Failed:       {failure_count}")
    print("-" * 50)
    
    # Print per-file details
    if results:
        print()
        print("File Details:")
        for result in results:
            if result["status"] == "success":
                print(f"  [OK] {result['input']} -> {result['output']}")
            else:
                print(f"  [FAIL] {result['input']}: {result.get('error', 'unknown error')}")
    
    print("=" * 50)
```

#### 3.3 Modified `main()` Function

```python
def main():
    """Main function to orchestrate the audio processing workflow."""
    args = parse_arguments()
    
    if args.folder:
        # Folder processing mode
        from utils import validate_folder, get_audio_files
        
        is_valid, error_msg = validate_folder(args.folder)
        if not is_valid:
            print(f"Error: {error_msg}", file=sys.stderr)
            sys.exit(1)
        
        audio_files = get_audio_files(args.folder)
        process_folder(args, audio_files)
    
    else:
        # Single file mode (existing logic)
        # ... existing code unchanged ...
```

---

### 4. [`README.md`](../README.md)

Add documentation for the `--folder` option:

```markdown
## Command-Line Arguments

| Argument | Short | Default | Description |
|----------|-------|---------|-------------|
| `--input` | `-i` | (required) | Path to input audio file (or use `--folder`) |
| `--folder` | `-f` | (optional) | Path to folder containing audio files to process |
| `--output` | `-o` | `<input>_pauses.<ext>` | Path to output audio file |
| `--multiplier` | `-m` | `5.0` | Factor to scale silence duration |
| `--threshold` | `-t` | `-40.0` | Silence threshold in dBFS |
| `--min-silence-duration` | `-s` | `750.0` | Minimum silence duration in milliseconds |
| `--overlap` | `-b` | `150.0` | Overlap buffer in ms before silence |

> **Note:** `--input` and `--folder` are mutually exclusive.

## Folder Processing

Process all audio files in a folder with the same parameters:

```bash
python main.py --folder ./recordings --multiplier 3.0 --threshold -35.0
```

- Only top-level files are processed (no recursion)
- Output files are saved in the same directory with `_pauses` suffix
- Failed files are skipped; processing continues with remaining files
- A batch summary is printed at the end
```

---

## File Processing Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI as cli.py
    participant Main as main.py
    participant Utils as utils.py
    participant FS as File System
    
    User->>CLI: Run with --folder ./audio -m 3.0
    CLI->>CLI: Validate mutual exclusivity
    CLI->>Utils: validate_folder()
    Utils->>FS: Check directory exists
    FS-->>Utils: OK
    Utils->>Utils: Scan for audio files
    Utils-->>CLI: List of audio files
    CLI->>Main: process_folder(args, files)
    Main->>Main: For each file:
    loop Per File
        Main->>Main: process_single_file()
        Main->>Main: load_audio()
        Main->>Main: detect_silence()
        Main->>Main: extend_silence()
        Main->>Main: save_audio()
        Main->>Main: Record success/failure
    end
    Main->>CLI: Return batch summary
    CLI->>User: Print batch report
```

## Error Handling Strategy

| Error Type | Behavior |
|------------|----------|
| Invalid folder path | Exit with error message |
| No audio files in folder | Exit with error message |
| Both `--input` and `--folder` provided | Exit with error message |
| Neither `--input` nor `--folder` provided | Exit with error message |
| Single file load failure in folder mode | Skip file, continue, record failure |
| Single file save failure in folder mode | Skip file, continue, record failure |
| No silence detected | Save original file, mark as "no_silence" |

## Edge Cases

1. **Empty folder**: Detected during validation, user receives clear error
2. **Mixed file types**: Only supported formats (`.wav`, `.mp3`, `.ogg`, `.flac`) are processed
3. **File permissions**: Permission errors are caught and recorded as failures
4. **Corrupted audio files**: Caught by `load_audio()`, recorded as failure
5. **Large folders**: Processed sequentially to manage memory
