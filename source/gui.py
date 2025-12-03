import flet
from flet import (
    Column,
    ElevatedButton,
    FilePicker,
    FilePickerResultEvent,
    Page,
    Row,
    Text,
    icons,
)
import pathlib
import cut
import tempfile
import os
import base64
import zipfile
import io


def main(page: Page):
    # Selected files is now a list in the outer scope
    selected_files = []
    # Storage for processed files in web mode
    processed_files = []
    # Temporary directory for web mode file operations
    temp_dir = tempfile.mkdtemp() if page.web else None

    # Pick files dialog
    def pick_files_result(e: FilePickerResultEvent):
        selected_files_text.value = (
            ", ".join(map(lambda f: f.name, e.files)) if e.files else None
        )
        # Clear and repopulate selected_files list
        selected_files.clear()
        selected_files.extend(e.files)
        selected_files_text.update()

    pick_files_dialog = FilePicker(on_result=pick_files_result)
    selected_files_text = Text()

    # Open directory dialog
    def get_directory_result(e: FilePickerResultEvent):
        directory_path.value = e.path if e.path else None
        directory_path.update()

    get_directory_dialog = FilePicker(on_result=get_directory_result)
    directory_path = Text()

    # Save file dialog for individual downloads
    def save_file_result(e: FilePickerResultEvent):
        if e.path and hasattr(save_file_result, 'current_file'):
            # Copy the file to the selected location
            import shutil
            shutil.copy2(save_file_result.current_file, e.path)
            status_text.value = f"File saved to: {e.path}"
            status_text.update()

    save_file_dialog = FilePicker(on_result=save_file_result)

    def create_download_button(file_path):
        """Create a download button for a processed file"""
        def download_file(_):
            # Store the file path for the save dialog
            save_file_result.current_file = file_path
            # Trigger save dialog with suggested filename
            save_file_dialog.save_file(
                file_name=os.path.basename(file_path)
            )
        
        return ElevatedButton(
            text=f"Download {os.path.basename(file_path)}",
            icon=icons.DOWNLOAD,
            on_click=download_file
        )

    def cut_and_save(_):
        if page.web:
            # Web mode: process files and save to temp directory
            status_text.value = "Processing images..."
            status_text.update()
            
            processed_files.clear()
            download_buttons_column.controls.clear()
            
            processed_count = 0
            for file in selected_files:
                try:
                    cutter = cut.Cutter(file.path)
                    # Save to temp directory
                    cutter.save(pathlib.Path(temp_dir))
                    
                    # Add processed file paths
                    base_name = pathlib.Path(file.path).stem
                    suffix = pathlib.Path(file.path).suffix
                    r_path = os.path.join(temp_dir, f"{base_name}_r{suffix}")
                    l_path = os.path.join(temp_dir, f"{base_name}_l{suffix}")
                    
                    processed_files.extend([r_path, l_path])
                    processed_count += 1
                except Exception as e:
                    status_text.value = f"Error processing {file.name}: {str(e)}"
                    status_text.update()
                    return
            
            # Create download buttons for each processed file
            for file_path in processed_files:
                download_buttons_column.controls.append(
                    create_download_button(file_path)
                )
            
            status_text.value = f"✓ Processed {processed_count} image(s). Click buttons below to download files:"
            download_buttons_column.update()
            status_text.update()
        else:
            # Desktop mode: use selected directory
            for file in selected_files:
                cutter = cut.Cutter(file.path)
                cutter.save(pathlib.Path(directory_path.value))
            status_text.value = f"✓ Processed {len(selected_files)} image(s)."
            status_text.update()

    # Status text for feedback
    status_text = Text()
    
    # Column for download buttons in web mode
    download_buttons_column = Column()

    # hide all dialogs in overlay
    page.overlay.extend([pick_files_dialog, get_directory_dialog, save_file_dialog])

    page.add(
        Row(
            [
                ElevatedButton(
                    "Pick files",
                    icon=icons.UPLOAD_FILE,
                    on_click=lambda _: pick_files_dialog.pick_files(
                        allow_multiple=True
                    ),
                ),
                selected_files_text,
            ]
        ),
        Row(
            [
                ElevatedButton(
                    "Open directory",
                    icon=icons.FOLDER_OPEN,
                    on_click=lambda _: get_directory_dialog.get_directory_path(),
                    disabled=page.web,
                ),
                directory_path,
            ]
        ),
        Row(
            [
                ElevatedButton(
                    "Process & Save",
                    icon=icons.SAVE,
                    on_click=cut_and_save,
                ),
            ]
        ),
        Row([status_text]),
        download_buttons_column,
    )


# Web application configuration
flet.app(
    target=main,
    view=flet.WEB_BROWSER,
    port=8000,
    host="0.0.0.0"
)
