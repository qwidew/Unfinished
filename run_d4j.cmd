@echo off
REM AID-D4J Windows 运行脚本（WSL 桥接模式）
set D4J_HOME=/opt/defects4j
python -m aid_reproduce_d4j.main %*
