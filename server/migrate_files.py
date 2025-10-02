import os
import shutil


def migrate_files():
    """Migrate existing files to the new structure."""
    # Define file mappings (old_path -> new_path)
    file_mappings = {
        'ai_processor.py': 'app/services/ai.py',
        'code_review.py': 'app/services/code_review.py',
        'pdf_generator.py': 'app/services/pdf.py',
        'database.py': 'app/db/database.py',
    }

    # Create necessary directories
    for new_path in file_mappings.values():
        os.makedirs(os.path.dirname(new_path), exist_ok=True)

    # Move files
    for old_path, new_path in file_mappings.items():
        if os.path.exists(old_path):
            shutil.move(old_path, new_path)
            print(f"Moved {old_path} to {new_path}")
        else:
            print(f"Warning: {old_path} not found")

    # Remove old files that are no longer needed
    old_files = ['app.py', 'design_analysis_service.py']
    for file in old_files:
        if os.path.exists(file):
            os.remove(file)
            print(f"Removed {file}")


if __name__ == "__main__":
    migrate_files()
