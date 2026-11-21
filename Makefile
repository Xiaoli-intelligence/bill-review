# billkit 开发/构建/部署快捷命令
.PHONY: install build dev-backend dev-frontend serve verify test docker docker-down clean

install:            ## 安装后端(可编辑)与前端依赖
	pip install -e '.[xlsx]'
	cd web && npm install

build:              ## 构建在线 SPA(dist-app) + 离线单文件(dist)
	cd web && npm run build

dev-backend:        ## 本地后端（:8787，导入 sample 数据）
	PYTHONPATH=src python3 -m billkit serve --input sample/ledger.sample.csv --db build/billkit.db --port 8787 --open

dev-frontend:       ## 前端热更（:5173，/api 代理到 8787）
	cd web && npm run dev

serve:              ## 生产式启动（托管 dist-app SPA）
	PYTHONPATH=src python3 -m billkit serve --db build/billkit.db --host 0.0.0.0 --port 8787

verify:             ## 全量自检门禁
	bash scripts/verify.sh

test:               ## 单元 + 服务端测试
	PYTHONPATH=src python3 tests/test_billkit.py

docker:             ## 构建并启动容器（数据卷 ./data）
	docker compose up --build

docker-down:        ## 停止容器
	docker compose down

clean:
	rm -rf build
