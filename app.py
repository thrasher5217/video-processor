from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
from werkzeug.utils import secure_filename
import os
import json
import tempfile
import subprocess
import random
import shutil
from datetime import datetime
from pathlib import Path
import threading
import time
import zipfile

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Configuration
UPLOAD_FOLDER = '/app/data/uploads' if os.path.exists('/app/data') else 'uploads'
OUTPUT_FOLDER = '/app/data/outputs' if os.path.exists('/app/data') else 'outputs'
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'avi', 'mkv'}
ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'm4a', 'aac', 'flac'}

# Create directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5000 * 1024 * 1024  # 5GB max

# Global processing state
processing_status = {
    'is_processing': False,
    'current_account': None,
    'progress': 0,
    'total': 0,
    'logs': [],
    'output_files': []
}

def log_message(message):
    """Add message to processing logs"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {message}"
    processing_status['logs'].append(log_entry)
    print(log_entry)
    # Keep only last 1000 log entries
    if len(processing_status['logs']) > 1000:
        processing_status['logs'] = processing_status['logs'][-1000:]

def allowed_file(filename, file_type='video'):
    """Check if file extension is allowed"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    if file_type == 'video':
        return ext in ALLOWED_VIDEO_EXTENSIONS
    elif file_type == 'audio':
        return ext in ALLOWED_AUDIO_EXTENSIONS
    return False

def get_account_folder(account_name):
    """Get folder path for an account"""
    folder = os.path.join(UPLOAD_FOLDER, secure_filename(account_name))
    os.makedirs(folder, exist_ok=True)
    return folder

def get_account_subfolders(account_name):
    """Get all subfolder paths for an account"""
    base = get_account_folder(account_name)
    folders = {
        'aroll': os.path.join(base, 'aroll'),
        'product': os.path.join(base, 'product'),
        'output': os.path.join(OUTPUT_FOLDER, secure_filename(account_name))
    }
    for folder in folders.values():
        os.makedirs(folder, exist_ok=True)
    return folders

def get_audio_folder():
    """Get shared audio folder path"""
    folder = os.path.join(UPLOAD_FOLDER, 'shared_audio')
    os.makedirs(folder, exist_ok=True)
    return folder

def process_video_segment(aroll_path, product_path, audio_path, output_path, product_name):
    """Process a single video: A-roll + product clip + audio"""
    log_message(f"  Processing: {product_name}")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Temporary files
        temp_aroll = os.path.join(temp_dir, 'aroll_segment.mp4')
        temp_product_fast = os.path.join(temp_dir, 'product_fast.mp4')
        temp_product_reversed = os.path.join(temp_dir, 'product_rev.mp4')
        temp_product_concat = os.path.join(temp_dir, 'product_concat.mp4')
        temp_product_processed = os.path.join(temp_dir, 'product_processed.mp4')
        temp_video = os.path.join(temp_dir, 'video_concat.mp4')
        concat_file = os.path.join(temp_dir, 'concat.txt')
        concat_product_file = os.path.join(temp_dir, 'concat_product.txt')
        
        # Get A-roll duration
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', 
             '-of', 'default=noprint_wrappers=1:nokey=1', aroll_path],
            capture_output=True, text=True
        )
        
        if result.returncode != 0:
            raise Exception("Failed to read A-roll duration")
        
        duration = float(result.stdout.strip())
        
        # Calculate random start time for 3-second segment
        if duration > 3:
            start_time = random.randint(0, int(duration - 3))
        else:
            start_time = 0
        
        log_message(f"    Extracting 3s A-roll from {start_time}s...")
        
        # Extract 3-second A-roll segment with HDR conversion
        cmd = [
            'ffmpeg', '-y', '-ss', str(start_time), '-i', aroll_path, '-t', '3',
            '-vf', 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,scale=1072:1928:flags=lanczos',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
            '-an', temp_aroll
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        # Fallback to simpler conversion if HDR fails
        if not os.path.exists(temp_aroll) or os.path.getsize(temp_aroll) == 0:
            log_message(f"    HDR conversion failed, trying simpler conversion...")
            cmd = [
                'ffmpeg', '-y', '-ss', str(start_time), '-i', aroll_path, '-t', '3',
                '-vf', 'scale=1072:1928:flags=lanczos,format=yuv420p',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
                '-an', temp_aroll
            ]
            subprocess.run(cmd, capture_output=True, check=True)
        
        if not os.path.exists(temp_aroll):
            raise Exception("Failed to extract A-roll segment")
        
        log_message(f"    Applying 2-clip effect to product clip...")
        
        # Speed up product clip to 1.5x
        cmd = [
            'ffmpeg', '-y', '-i', product_path,
            '-filter:v', 'setpts=PTS/1.5',
            '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23',
            temp_product_fast
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # Reverse the sped-up clip
        cmd = [
            'ffmpeg', '-y', '-i', temp_product_fast,
            '-vf', 'reverse',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
            temp_product_reversed
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # Concatenate forward + reversed
        with open(concat_product_file, 'w') as f:
            f.write(f"file '{temp_product_fast}'\n")
            f.write(f"file '{temp_product_reversed}'\n")
        
        cmd = [
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat_product_file,
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
            temp_product_concat
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # Get concatenated duration
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', temp_product_concat],
            capture_output=True, text=True, check=True
        )
        
        concat_duration = float(result.stdout.strip())
        
        # Trim to 5 seconds
        if concat_duration > 5:
            trim_start = random.randint(0, int(concat_duration - 5))
        else:
            trim_start = 0
        
        log_message(f"    Trimming product to 5s from {trim_start}s...")
        
        cmd = [
            'ffmpeg', '-y', '-ss', str(trim_start), '-i', temp_product_concat, '-t', '5',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
            temp_product_processed
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        log_message(f"    Combining A-roll and product...")
        
        # Concatenate A-roll and product
        with open(concat_file, 'w') as f:
            f.write(f"file '{temp_aroll}'\n")
            f.write(f"file '{temp_product_processed}'\n")
        
        cmd = [
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', concat_file,
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-r', '30',
            '-pix_fmt', 'yuv420p', '-an', temp_video
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # Get video duration
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', temp_video],
            capture_output=True, text=True, check=True
        )
        
        video_duration = result.stdout.strip()
        
        log_message(f"    Adding audio...")
        
        # Add audio
        cmd = [
            'ffmpeg', '-y', '-i', temp_video, '-stream_loop', '-1', '-i', audio_path,
            '-t', video_duration, '-map', '0:v:0', '-map', '1:a:0',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
            output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
            log_message(f"  ✓ Created: {product_name}")
            return True
        else:
            raise Exception("Output file too small or missing")
            
    except Exception as e:
        log_message(f"  ✗ Failed: {product_name} - {str(e)}")
        return False
    
    finally:
        # Clean up temp directory
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

def process_account(account_name, shared_audio_files):
    """Process videos for one account"""
    log_message(f"\n{'='*50}")
    log_message(f"Processing Account: {account_name}")
    log_message(f"{'='*50}")
    
    processing_status['current_account'] = account_name
    
    folders = get_account_subfolders(account_name)
    aroll_folder = folders['aroll']
    product_folder = folders['product']
    output_folder = folders['output']
    
    # Get video files
    aroll_files = [os.path.join(aroll_folder, f) for f in os.listdir(aroll_folder) 
                   if allowed_file(f, 'video')]
    product_files = [os.path.join(product_folder, f) for f in os.listdir(product_folder) 
                     if allowed_file(f, 'video')]
    
    log_message(f"Found {len(aroll_files)} A-roll videos")
    log_message(f"Found {len(product_files)} product videos")
    
    if not aroll_files:
        log_message(f"✗ No A-roll videos found for {account_name}")
        return 0
    
    if not product_files:
        log_message(f"✗ No product videos found for {account_name}")
        return 0
    
    # Shuffle A-roll files
    random.shuffle(aroll_files)
    
    successful = 0
    total = len(product_files)
    
    # Process each product video
    for idx, product_path in enumerate(product_files):
        processing_status['progress'] = idx + 1
        processing_status['total'] = total
        
        product_name = os.path.basename(product_path)
        product_base = os.path.splitext(product_name)[0]
        
        # Select A-roll (cycle through shuffled list)
        aroll_path = aroll_files[idx % len(aroll_files)]
        
        # Select audio (cycle through shuffled list)
        audio_path = shared_audio_files[idx % len(shared_audio_files)]
        
        # Output file
        output_filename = f"{product_base}_edited.mp4"
        output_path = os.path.join(output_folder, output_filename)
        
        # Process video
        if process_video_segment(aroll_path, product_path, audio_path, output_path, product_name):
            successful += 1
            processing_status['output_files'].append({
                'account': account_name,
                'filename': output_filename,
                'path': output_path
            })
    
    log_message(f"\n✓ Account '{account_name}' complete: {successful}/{total} videos processed")
    return successful

def process_all_accounts():
    """Main processing function for all accounts"""
    processing_status['is_processing'] = True
    processing_status['logs'] = []
    processing_status['output_files'] = []
    
    try:
        log_message("="*50)
        log_message("STARTING MULTI-ACCOUNT VIDEO PROCESSING")
        log_message("="*50)
        
        # Get all account folders
        accounts = []
        for item in os.listdir(UPLOAD_FOLDER):
            item_path = os.path.join(UPLOAD_FOLDER, item)
            if os.path.isdir(item_path) and item != 'shared_audio':
                accounts.append(item)
        
        if not accounts:
            log_message("✗ No accounts found. Please upload files first.")
            return
        
        log_message(f"Found {len(accounts)} account(s): {', '.join(accounts)}")
        
        # Get shared audio files
        audio_folder = get_audio_folder()
        audio_files = [os.path.join(audio_folder, f) for f in os.listdir(audio_folder) 
                      if allowed_file(f, 'audio')]
        
        log_message(f"Found {len(audio_files)} shared audio files")
        
        if not audio_files:
            log_message("✗ No audio files found. Please upload audio files first.")
            return
        
        # Shuffle audio files
        random.shuffle(audio_files)
        
        # Process each account
        total_successful = 0
        
        for account_name in accounts:
            total_successful += process_account(account_name, audio_files)
        
        log_message(f"\n{'='*50}")
        log_message(f"ALL PROCESSING COMPLETE")
        log_message(f"{'='*50}")
        log_message(f"Total accounts: {len(accounts)}")
        log_message(f"Total videos created: {total_successful}")
        
    except Exception as e:
        log_message(f"✗ ERROR: {str(e)}")
        import traceback
        log_message(traceback.format_exc())
    
    finally:
        processing_status['is_processing'] = False
        processing_status['current_account'] = None
        processing_status['progress'] = 0
        processing_status['total'] = 0

# Routes

@app.route('/')
def index():
    """Main dashboard"""
    # Get list of uploaded accounts
    accounts = []
    if os.path.exists(UPLOAD_FOLDER):
        for item in os.listdir(UPLOAD_FOLDER):
            item_path = os.path.join(UPLOAD_FOLDER, item)
            if os.path.isdir(item_path) and item != 'shared_audio':
                folders = get_account_subfolders(item)
                aroll_count = len([f for f in os.listdir(folders['aroll']) if allowed_file(f, 'video')])
                product_count = len([f for f in os.listdir(folders['product']) if allowed_file(f, 'video')])
                
                accounts.append({
                    'name': item,
                    'aroll_count': aroll_count,
                    'product_count': product_count
                })
    
    # Get audio file count
    audio_folder = get_audio_folder()
    audio_count = len([f for f in os.listdir(audio_folder) if allowed_file(f, 'audio')])
    
    return render_template('index.html', 
                         accounts=accounts,
                         audio_count=audio_count,
                         processing_status=processing_status)

@app.route('/upload/audio', methods=['POST'])
def upload_audio():
    """Upload audio files"""
    if 'files[]' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files[]')
    audio_folder = get_audio_folder()
    
    uploaded = 0
    for file in files:
        if file and allowed_file(file.filename, 'audio'):
            filename = secure_filename(file.filename)
            file.save(os.path.join(audio_folder, filename))
            uploaded += 1
    
    return jsonify({
        'success': True,
        'uploaded': uploaded,
        'total': len(files)
    })

@app.route('/upload/account/<account_name>/<folder_type>', methods=['POST'])
def upload_account_files(account_name, folder_type):
    """Upload A-roll or Product files for an account"""
    if 'files[]' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    if folder_type not in ['aroll', 'product']:
        return jsonify({'error': 'Invalid folder type'}), 400
    
    files = request.files.getlist('files[]')
    folders = get_account_subfolders(account_name)
    target_folder = folders[folder_type]
    
    uploaded = 0
    for file in files:
        if file and allowed_file(file.filename, 'video'):
            filename = secure_filename(file.filename)
            file.save(os.path.join(target_folder, filename))
            uploaded += 1
    
    return jsonify({
        'success': True,
        'uploaded': uploaded,
        'total': len(files)
    })

@app.route('/accounts')
def list_accounts():
    """Get list of all accounts with file counts"""
    accounts = []
    if os.path.exists(UPLOAD_FOLDER):
        for item in os.listdir(UPLOAD_FOLDER):
            item_path = os.path.join(UPLOAD_FOLDER, item)
            if os.path.isdir(item_path) and item != 'shared_audio':
                folders = get_account_subfolders(item)
                aroll_count = len([f for f in os.listdir(folders['aroll']) if allowed_file(f, 'video')])
                product_count = len([f for f in os.listdir(folders['product']) if allowed_file(f, 'video')])
                
                accounts.append({
                    'name': item,
                    'aroll_count': aroll_count,
                    'product_count': product_count
                })
    
    audio_folder = get_audio_folder()
    audio_count = len([f for f in os.listdir(audio_folder) if allowed_file(f, 'audio')])
    
    return jsonify({
        'accounts': accounts,
        'audio_count': audio_count
    })

@app.route('/delete/account/<account_name>', methods=['POST'])
def delete_account(account_name):
    """Delete an account and all its files"""
    account_folder = get_account_folder(account_name)
    if os.path.exists(account_folder):
        shutil.rmtree(account_folder)
    
    output_folder = os.path.join(OUTPUT_FOLDER, secure_filename(account_name))
    if os.path.exists(output_folder):
        shutil.rmtree(output_folder)
    
    return jsonify({'success': True})

@app.route('/delete/audio', methods=['POST'])
def delete_audio():
    """Delete all audio files"""
    audio_folder = get_audio_folder()
    for file in os.listdir(audio_folder):
        os.remove(os.path.join(audio_folder, file))
    
    return jsonify({'success': True})

@app.route('/process/start', methods=['POST'])
def start_processing():
    """Start processing all accounts"""
    if processing_status['is_processing']:
        return jsonify({'error': 'Processing already in progress'}), 400
    
    # Start processing in background thread
    thread = threading.Thread(target=process_all_accounts)
    thread.daemon = True
    thread.start()
    
    return jsonify({'success': True})

@app.route('/status')
def get_status():
    """Get current processing status"""
    return jsonify(processing_status)

@app.route('/logs')
def get_logs():
    """Get processing logs"""
    return jsonify({'logs': processing_status['logs']})

@app.route('/download/<account_name>')
def download_account_zip(account_name):
    """Download all processed videos for an account as a zip"""
    output_folder = os.path.join(OUTPUT_FOLDER, secure_filename(account_name))
    
    if not os.path.exists(output_folder):
        return jsonify({'error': 'No files found for this account'}), 404
    
    # Create zip file
    zip_path = os.path.join(tempfile.gettempdir(), f"{account_name}_videos.zip")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in os.listdir(output_folder):
            file_path = os.path.join(output_folder, file)
            if os.path.isfile(file_path):
                zipf.write(file_path, file)
    
    return send_file(zip_path, 
                    as_attachment=True, 
                    download_name=f"{account_name}_videos.zip",
                    mimetype='application/zip')

@app.route('/download/all')
def download_all_zip():
    """Download all processed videos as a zip"""
    if not os.path.exists(OUTPUT_FOLDER):
        return jsonify({'error': 'No output files found'}), 404
    
    # Create zip file
    zip_path = os.path.join(tempfile.gettempdir(), f"all_videos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for account_folder in os.listdir(OUTPUT_FOLDER):
            account_path = os.path.join(OUTPUT_FOLDER, account_folder)
            if os.path.isdir(account_path):
                for file in os.listdir(account_path):
                    file_path = os.path.join(account_path, file)
                    if os.path.isfile(file_path):
                        # Store with account name as subfolder
                        zipf.write(file_path, os.path.join(account_folder, file))
    
    return send_file(zip_path, 
                    as_attachment=True, 
                    download_name=f"all_videos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                    mimetype='application/zip')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
