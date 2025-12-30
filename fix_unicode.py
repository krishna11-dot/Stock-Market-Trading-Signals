"""Quick script to fix Unicode issues on Windows."""

import os
import glob

# Unicode to ASCII replacements
REPLACEMENTS = {
    '-': '-',
    '=': '=',
    '+': '+',
    '+': '+',
    '+': '+',
    '+': '+',
    '+': '+',
    '+': '+',
    '|': '|',
    '#': '#',
    '.': '.'
}

def fix_file(filepath):
    """Replace Unicode characters in a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content
        for unicode_char, ascii_char in REPLACEMENTS.items():
            content = content.replace(unicode_char, ascii_char)

        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Fixed: {filepath}")
            return True
        return False
    except Exception as e:
        print(f"Error fixing {filepath}: {e}")
        return False

def main():
    """Fix all Python files in the project."""
    python_files = []

    # Get all .py files in project (exclude .venv)
    for root, dirs, files in os.walk('.'):
        # Skip .venv directory
        if '.venv' in root or '__pycache__' in root:
            continue

        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))

    print(f"Found {len(python_files)} Python files\n")

    fixed_count = 0
    for filepath in python_files:
        if fix_file(filepath):
            fixed_count += 1

    print(f"\n[OK] Fixed {fixed_count} files")

if __name__ == "__main__":
    main()