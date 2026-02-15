# Video Processor for Render

Multi-account video editor for "Jesus vs The Devil" series. Upload videos via web interface, process them in the cloud, and download the results.

## Features

- ✅ **Multi-Account Support** - Process videos for multiple accounts in one batch
- ✅ **Drag & Drop Upload** - Easy file uploads via web browser
- ✅ **Automated Processing** - Same video effects as your Automator app
- ✅ **Web Dashboard** - Monitor progress in real-time
- ✅ **Batch Download** - Download all results as ZIP files
- ✅ **No Setup Required** - No Google Drive, no OAuth, just upload and process

## Video Processing

For each product video:
1. Extracts random 3-second segment from A-roll
2. Applies 2-clip effect to product clip (1.5x speed → reverse → concatenate)
3. Trims combined product clip to 5 seconds
4. Combines A-roll (3s) + product (5s) = 8-second final video
5. Adds random audio from shared audio folder
6. Creates downloadable final video

## How It Works

### Step 1: Upload Shared Audio Files
- Upload MP3, WAV, M4A, AAC, or FLAC files
- These audio files are used across ALL accounts
- Drag & drop or click to browse

### Step 2: Upload Files for Each Account
For each account:
- **Create account** by clicking "Add New Account"
- **Upload A-Roll videos** - Source clips for 3-second segments
- **Upload Product videos** - Clips to be edited

### Step 3: Process
- Click "Start Processing All Accounts"
- Watch real-time progress and logs
- Processing happens in the background

### Step 4: Download
- Download all videos as one ZIP
- Or download by individual account
- Files organized by account name

## Deploy to Render

### Quick Deploy

1. **Push to GitHub**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR-USERNAME/video-processor.git
   git push -u origin main
   ```

2. **Deploy on Render**:
   - Go to https://dashboard.render.com/
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Settings:
     - **Name**: `video-processor`
     - **Environment**: Docker
     - **Plan**: Standard ($25/month - needed for processing power)
     - **Disk**: Add persistent disk
       - Name: `data`
       - Mount Path: `/app/data`
       - Size: 20GB (or more depending on your needs)
   - Click "Create Web Service"

3. **Done!** Visit your Render URL and start uploading files

### Render Settings

**Plan Requirements:**
- **Minimum**: Standard plan ($25/month)
- **RAM**: 2GB (Standard plan provides this)
- **Disk**: 20GB+ recommended for temporary file storage

**Disk Configuration:**
- Name: `data`
- Mount Path: `/app/data`
- Size: Start with 20GB, increase if needed

The disk is used for:
- Uploaded files (A-roll, Product, Audio)
- Temporary processing files
- Final output files

## File Size Limits

- **Max upload size**: 5GB per request
- **Recommended video length**: Under 2 minutes each
- **Concurrent uploads**: Upload in batches if you have many files

## Processing Speed

On Render Standard plan:
- ~1-2 videos processed per minute
- Depends on video resolution and length
- Higher plans = faster processing

## Cost Estimate

**Render Costs:**
- Standard Plan: $25/month (includes 2GB RAM)
- 20GB Disk: ~$2.50/month
- **Total**: ~$27.50/month

No other costs - no Google Drive API, no OAuth setup, no external services.

## Local Testing

Before deploying to Render, test locally:

```bash
# Make test script executable
chmod +x test-local.sh

# Run local server
./test-local.sh
```

Then visit: http://localhost:5000

## Troubleshooting

### "Upload failed"
- Check file size (max 5GB per upload)
- Ensure files are valid video/audio formats
- Try uploading in smaller batches

### "Processing too slow"
- Upgrade to Render Pro plan for more CPU/RAM
- Process fewer accounts at once
- Use shorter/lower resolution videos

### "Out of disk space"
- Increase disk size in Render dashboard
- Delete old processed files
- Clear uploaded files after downloading

### "Server not responding"
- Check Render logs for errors
- Ensure FFmpeg is properly installed (it's in the Docker image)
- Restart the service from Render dashboard

## Advanced: Schedule Daily Processing

To automatically process new uploads daily:

1. Upload your files via the web interface
2. Create a Render Cron Job:
   - Go to Render Dashboard → "New +" → "Cron Job"
   - Command: `curl -X POST https://YOUR-URL.onrender.com/process/start`
   - Schedule: `0 2 * * *` (runs at 2 AM daily)

## File Structure

```
video-processor-render/
├── app.py                 # Main Flask application
├── templates/
│   └── index.html        # Web dashboard
├── requirements.txt      # Python dependencies
├── Dockerfile           # Container with FFmpeg
├── render.yaml          # Render configuration
└── test-local.sh        # Local testing script

Runtime directories (created automatically):
├── uploads/             # Uploaded files
│   ├── shared_audio/   # Audio files
│   └── [accounts]/     # Account folders
│       ├── aroll/      # A-roll videos
│       └── product/    # Product videos
└── outputs/            # Processed videos
    └── [accounts]/     # Organized by account
```

## Comparison with Original Automator App

**Same:**
- All video processing logic (A-roll extraction, 2-clip effect, audio)
- Multi-account support
- Random shuffling of A-roll and audio
- 8-second final videos (3s A-roll + 5s product)

**Different:**
- Cloud-based instead of local Mac
- Web upload instead of drag-and-drop to app
- Download results instead of Desktop output
- Can access from anywhere instead of just your Mac
- Persistent storage instead of temporary processing

## Support

Issues? Check:
1. Render service logs (in dashboard)
2. Processing logs (in web interface)
3. Disk space usage (in Render dashboard)
4. Upload file formats and sizes

## What's Next?

After deploying:
1. Bookmark your Render URL
2. Upload your files
3. Process and download
4. Optionally set up daily auto-processing
5. Scale up disk/plan as needed
