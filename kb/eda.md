## License Server 連不上

啟動工具時出現 "Cannot connect to license server" 或連 27000@host 被拒（Connection refused、-15 類錯誤）。常見原因是 license daemon（lmgrd）沒啟動、LM_LICENSE_FILE 指向錯誤的主機或埠號、防火牆擋住連線。處理方式：用 lmutil lmstat -a 查伺服器狀態、檢查 LM_LICENSE_FILE 設定、確認 lmgrd 與 vendor daemon 的埠號都有開放。

## License 數量用完

出現 "Licensed number of users already reached"，代表該功能的授權已全部被借出。常見原因是同時送出太多工作，或異常結束的工作沒有歸還授權。處理方式：用 lmutil lmstat -a 查誰在使用、結束殘留的程序、在排程器設定 license 資源上限讓工作排隊。

## License 過期或功能未授權

出現 "Feature has expired" 或 "No such feature exists"。常見原因是授權檔過期、沒有購買該功能、授權檔更新後 daemon 沒有重新讀取、工具版本比授權新。處理方式：檢查授權檔的到期日與 feature 名稱、執行 lmutil lmreread、向授權管理者確認。

## Scratch 暫存磁碟或配額不足

EDA 工作寫入 /scratch 或暫存目錄時出現 "No space left on device" 或 "Disk quota exceeded"。常見原因是舊工作的暫存資料沒清、中間結果資料庫過大、inode 用完。處理方式：用 df -h、df -i、quota 確認、清除已結束工作的暫存目錄、把暫存目錄改到較大的磁碟後重跑。

## EDA 工作記憶體不足被終止

工作出現 "Killed"、exit code 137、"std::bad_alloc" 或排程器回報超過記憶體上限（TERM_MEMLIMIT、OUT_OF_MEMORY）。常見原因是申請的記憶體太少、版圖過大卻沒有分割處理、同一台機器上工作過多。處理方式：查 dmesg 是否有 OOM killer 紀錄、提高排程器的記憶體申請量、啟用階層式（hierarchical）處理或減少執行緒。

## 排程工作一直等待或被拒絕

Slurm 或 LSF 工作停在 PENDING，或送出時被拒。常見原因是申請的資源超過節點上限、佇列或分割區指定錯誤、節點離線、帳號達到使用限制。處理方式：Slurm 用 squeue 與 scontrol show job 看 Reason 欄位、LSF 用 bjobs -l 看 pending 原因、用 sinfo 或 bhosts 檢查節點狀態。

## 缺少共享函式庫

啟動時出現 "error while loading shared libraries: ... cannot open shared object file" 或 "version GLIBC_x.y not found"。常見原因是缺少系統套件、LD_LIBRARY_PATH 設定錯誤、作業系統版本不在支援清單。處理方式：用 ldd 找出缺少的函式庫、安裝對應套件、核對工具支援的作業系統版本。

## 檔案權限不足

出現 "Permission denied"。常見原因是目錄擁有者或群組不對、腳本沒有執行權限、掛載為唯讀。處理方式：用 ls -l 與 id 確認權限和群組、用 namei -l 檢查整條路徑、調整群組或權限。

## Rule deck 或輸入檔找不到

DRC／LVS 啟動時出現 "No such file or directory"、無法開啟 rule deck、include 檔或版圖檔。常見原因是環境變數沒設定、相對路徑在不同工作目錄失效、PDK 版本目錄改變、NFS 沒掛載。處理方式：確認路徑與環境變數、檢查 include 的檔案、確認掛載狀態。

## LVS 比對不一致

LVS 結果為 "netlists do not match" 或 INCORRECT。常見原因是短路或開路、pin 或 net 名稱標籤錯誤、元件參數（W/L）不符、電源地沒有正確連接。處理方式：先看電源地的短路與開路、再核對 port 標籤、比對元件數量與參數。
