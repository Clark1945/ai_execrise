\## 資料庫連線逾時

HikariPool 出現 "Connection is not available, request timed out after 30000ms"，代表連線池被耗盡。常見原因是慢查詢長時間佔住連線，或程式沒有正確關閉連線。處理方式：檢查 maximumPoolSize、找出慢查詢、確認 try-with-resources 有關閉連線。



\## JVM 記憶體不足

出現 "java.lang.OutOfMemoryError: Java heap space"，代表堆積記憶體不夠。常見原因是記憶體洩漏或一次載入過大的資料集。處理方式：用 -Xmx 調大堆積、用 heap dump 分析大物件、改成分頁或串流處理。



\## Redis 連線被拒

出現 "Connection refused" 連不上 Redis，通常是 Redis 服務沒啟動、埠號不對，或防火牆擋住 6379。處理方式：確認服務狀態、檢查 host 與 port 設定、測試網路連通。



\## 磁碟空間不足

出現 "No space left on device"，代表磁碟已滿，常見原因是 Log 檔沒有輪替而無限成長。處理方式：清理舊 Log、設定 logrotate、監控磁碟使用率。



\## 認證失敗 401

API 回傳 401 Unauthorized，代表 Token 缺少、過期或格式錯誤。處理方式：檢查 Authorization 標頭、確認 Token 有效期限、重新取得 Token。

