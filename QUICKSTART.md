# Quick Start - Deploy in 5 Minutes

## Prerequisites
- GitHub account
- Credit card for Render (Standard plan ~$25/month)

## Step 1: Push to GitHub (2 minutes)

```bash
# In the video-processor-render folder
git init
git add .
git commit -m "Initial commit"

# Create a new repo on GitHub, then:
git remote add origin https://github.com/YOUR-USERNAME/video-processor.git
git push -u origin main
```

## Step 2: Deploy to Render (2 minutes)

1. Go to https://dashboard.render.com/
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Configure:
   - **Name**: `video-processor`
   - **Environment**: Docker
   - **Plan**: Standard ($25/month)
5. Click **"Advanced"**:
   - Add **Disk**:
     - Name: `data`
     - Mount Path: `/app/data`
     - Size: `20` GB
6. Click **"Create Web Service"**

Wait 3-5 minutes for deployment...

## Step 3: Use It! (1 minute)

1. Visit your Render URL (shown in dashboard)
2. **Upload Audio Files** - drag & drop MP3s (shared across all accounts)
3. **Click "Add New Account"** - enter account name
4. **Upload A-Roll Videos** - drag & drop video files
5. **Upload Product Videos** - drag & drop video files
6. Repeat steps 3-5 for each account
7. **Click "Start Processing"**
8. Wait for processing to complete (watch logs in real-time)
9. **Download results** as ZIP file

Done! 🎉

## Example Workflow

### First Time Setup (5 minutes):
```
1. Upload 50 audio files → shared_audio/
2. Create "Account1"
   - Upload 10 A-roll videos
   - Upload 25 product videos
3. Create "Account2"  
   - Upload 8 A-roll videos
   - Upload 30 product videos
4. Click "Start Processing"
```

### Processing (automatic):
```
- Processes 25 videos for Account1
- Processes 30 videos for Account2
- Total: 55 final edited videos
- Time: ~30-60 minutes
```

### Download Results:
```
- Download "Account1_videos.zip" (25 videos)
- Download "Account2_videos.zip" (30 videos)
- Or download all as one ZIP
```

## Daily Workflow

After initial setup:

1. Upload new product videos for any account
2. Click "Start Processing"
3. Download new results

Or set up auto-processing (see README)

## Tips

✅ **Upload in batches** - If you have 100+ files, upload 20-30 at a time
✅ **Wait between uploads** - Let each batch finish uploading before next
✅ **Test with 1-2 videos first** - Make sure everything works before processing all files
✅ **Download and delete** - After downloading, you can delete accounts to free up space

## Cost

- **Render Standard**: $25/month
- **20GB Disk**: $2.50/month
- **Total**: ~$27.50/month

## Troubleshooting

**Upload stuck?**
- Refresh the page and try again
- Upload smaller batches

**Processing failed?**
- Check the logs (on the page)
- Verify video formats are MP4, MOV, AVI, or MKV
- Check Render service logs for errors

**Can't access Render URL?**
- Wait a few minutes after deployment
- Check Render dashboard for errors
- Make sure service is "Live"

**Out of space?**
- Go to Render dashboard → your service → Disks
- Increase disk size
- Or delete old accounts/files via the web interface

## Next Steps

After your first successful processing:

1. **Bookmark your Render URL**
2. **Set up auto-processing** (optional - see README)
3. **Adjust disk size** if needed based on your usage
4. **Upgrade to Pro plan** if you need faster processing

That's it! You now have a cloud-based video processor that works exactly like your Automator app, but accessible from anywhere.
