# Push CivicEye to GitHub

Follow these commands to push your project to GitHub:

## Step 1: Initialize Git Repository
```bash
git init
```

## Step 2: Add Remote Repository
```bash
git remote add origin https://github.com/sanketexe/CivicEye.git
```

## Step 3: Add All Files
```bash
git add .
```

## Step 4: Commit Files
```bash
git commit -m "Initial commit: CivicEye civic complaint platform"
```

## Step 5: Push to GitHub
```bash
git branch -M main
git push -u origin main
```

## Alternative: If Repository Already Has Content

If your GitHub repository already has files (like README.md), use:

```bash
git init
git remote add origin https://github.com/sanketexe/CivicEye.git
git add .
git commit -m "Initial commit: CivicEye civic complaint platform"
git pull origin main --allow-unrelated-histories
git push -u origin main
```

## Verify Upload

After pushing, check:
1. Visit: https://github.com/sanketexe/CivicEye
2. Verify all files are uploaded
3. Check that README.md displays properly

## Common Issues

### Authentication Required
If prompted for username/password:
- Use your GitHub username
- Use a Personal Access Token (not password)
- Generate token at: GitHub Settings > Developer settings > Personal access tokens

### Repository Not Empty
If you get "repository not empty" error:
```bash
git pull origin main --allow-unrelated-histories
git push -u origin main
```

### Large Files Warning
If you get warnings about large files:
- Check .gitignore is working
- Remove node_modules, .venv, etc. if accidentally added

## Success!
Once pushed, your CivicEye project will be available at:
https://github.com/sanketexe/CivicEye