import os
import zipfile
import shutil
from pathlib import Path
from PIL import Image
import io

# ---------- CONFIG ----------
ZIP_PATH      = "Egg_Plant_Dataset.zip"
OUTPUT_DIR    = "Egg_Plant_Dataset_reduced"
OUTPUT_ZIP    = "Egg_Plant_Dataset_reduced.zip"

MAX_SIZE      = 512        
QUALITY       = 90         
LOSSLESS      = False      
# ----------------------------

def process_nested_zips():
    dst_root = Path(OUTPUT_DIR)
    
    # Clean up previous runs
    if dst_root.exists():
        shutil.rmtree(dst_root)
    dst_root.mkdir(parents=True)

    total_in = 0
    total_out = 0
    processed_count = 0

    print(f"📂 Opening main zip: {ZIP_PATH}...")

    try:
        with zipfile.ZipFile(ZIP_PATH, 'r') as main_zip:
            # Find all inner zip files (e.g., Fungal.zip, Healthy.zip)
            inner_zips = [f for f in main_zip.namelist() if f.endswith('.zip')]
            
            if not inner_zips:
                print("❌ No inner zip files found. Are you sure this is the right file?")
                return

            for inner_zip_name in inner_zips:
                # Extract the class name from the inner zip name (e.g., "Fungal.zip" -> "Fungal")
                class_name = Path(inner_zip_name).stem
                print(f"\n📁 Processing class: {class_name}")

                # Read the inner zip file into memory
                with main_zip.open(inner_zip_name) as f:
                    inner_zip_data = f.read()

                # Open the inner zip from memory
                with zipfile.ZipFile(io.BytesIO(inner_zip_data), 'r') as inner_zip:
                    # Look through files in the inner zip
                    for file_info in inner_zip.infolist():
                        filename = file_info.filename
                        
                        if filename.endswith('/'): continue
                        
                        ext = Path(filename).suffix.lower()
                        if ext in [".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"]:
                            try:
                                # Read image directly from inner zip memory
                                img_data = inner_zip.read(file_info)
                                
                                with Image.open(io.BytesIO(img_data)) as im:
                                    im = im.convert("RGB")
                                    
                                    if MAX_SIZE:
                                        im.thumbnail((MAX_SIZE, MAX_SIZE), Image.LANCZOS)
                                    
                                    # Save into: Egg_Plant_Dataset_reduced / ClassName / image.webp
                                    out_path = dst_root / class_name / (Path(filename).stem + ".webp")
                                    out_path.parent.mkdir(parents=True, exist_ok=True)
                                    
                                    im.save(out_path, "WEBP", quality=QUALITY, lossless=LOSSLESS, method=6)
                                    
                                    total_in += len(img_data)
                                    total_out += out_path.stat().st_size
                                    processed_count += 1
                                    
                                    if processed_count % 50 == 0:
                                        print(f"  ... processed {processed_count} images")
                                        
                            except Exception as e:
                                print(f"  ⚠️ Skipped {filename}: {e}")

    except Exception as e:
         print(f"❌ Critical Error: {e}")
         return

    print("-" * 40)
    if total_in > 0:
        print(f"✅ Finished!")
        print(f"Total images: {processed_count}")
        print(f"Original size: {total_in/1e6:.2f} MB")
        print(f"Reduced size : {total_out/1e6:.2f} MB")
        print(f"Saved        : {(1 - total_out/total_in)*100:.1f}%")
    else:
        print("❌ No images were found inside the nested zips.")

def zip_output():
    if not os.path.exists(OUTPUT_DIR) or not os.listdir(OUTPUT_DIR):
        return
        
    print(f"\n📦 Zipping results to {OUTPUT_ZIP}...")
    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(OUTPUT_DIR):
            for f in files:
                fp = os.path.join(root, f)
                arc = os.path.relpath(fp, OUTPUT_DIR)
                z.write(fp, arc)
                
    size = os.path.getsize(OUTPUT_ZIP) / 1e6
    print(f"✅ Done! Zipped size: {size:.2f} MB")

if __name__ == "__main__":
    process_nested_zips()
    zip_output()