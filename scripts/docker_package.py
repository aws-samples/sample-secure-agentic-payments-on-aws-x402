"""Package Lambda deployment zip inside Docker container."""
import zipfile
import os

outpath = '/var/task/dist/payment_governor_lambda.zip'
srcdir = '/tmp/lambda-build'

os.chdir(srcdir)
count = 0
with zipfile.ZipFile(outpath, 'w', zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk('.'):
        for f in files:
            fp = os.path.join(root, f)
            arcname = fp[2:] if fp.startswith('./') else fp
            zf.write(fp, arcname)
            count += 1

size_mb = os.path.getsize(outpath) / (1024 * 1024)
print(f'SUCCESS: Package created with {count} files, size: {size_mb:.1f} MB')
