#!/bin/bash

echo "🚀 准备部署 Trip Viewer 到 waypal.ai..."

# 检查必要文件
echo "📋 检查部署文件..."
required_files=(
    "trip_viewer_production.py"
    "templates/trip_index.html"
    "templates/trip_viewer.html"
    "static/css/trip_viewer.css"
    "static/js/trip_viewer.js"
    "static/js/trip_index.js"
    "requirements_trip_viewer.txt"
    "Procfile_trip_viewer"
    "app/"
)

for file in "${required_files[@]}"; do
    if [ ! -e "$file" ]; then
        echo "❌ 缺少文件: $file"
        exit 1
    fi
done

echo "✅ 所有必要文件都存在"

# 创建部署目录
echo "📁 创建部署目录..."
mkdir -p waypal-trip-viewer-deployment
cd waypal-trip-viewer-deployment

# 复制文件
echo "📋 复制文件到部署目录..."
cp ../trip_viewer_production.py .
cp -r ../templates .
cp -r ../static .
cp -r ../app .
cp ../requirements_trip_viewer.txt requirements.txt
cp ../Procfile_trip_viewer Procfile

echo "✅ 文件复制完成"

echo ""
echo "🎯 部署选项："
echo ""
echo "1. Heroku 部署："
echo "   heroku create waypal-trip-viewer"
echo "   git init"
echo "   git add ."
echo "   git commit -m 'Deploy trip viewer to waypal.ai'"
echo "   git push heroku main"
echo ""
echo "2. Railway 部署："
echo "   railway init"
echo "   railway up"
echo ""
echo "3. Render 部署："
echo "   - 连接 GitHub 仓库到 Render"
echo "   - 选择 Python 环境"
echo "   - 设置构建命令: pip install -r requirements.txt"
echo "   - 设置启动命令: gunicorn trip_viewer_production:app"
echo ""
echo "4. Vercel 部署："
echo "   vercel --prod"
echo ""
echo "📝 部署完成后，确保将 waypal.ai 域名指向部署的服务器"
echo "🔗 测试 URL: https://waypal.ai/"
echo "🔗 API 文档: https://waypal.ai/docs"
echo ""
echo "✅ 部署准备完成！"
echo ""
echo "📋 部署文件结构："
echo "waypal-trip-viewer-deployment/"
echo "├── trip_viewer_production.py"
echo "├── templates/"
echo "├── static/"
echo "├── app/"
echo "├── requirements.txt"
echo "└── Procfile"












