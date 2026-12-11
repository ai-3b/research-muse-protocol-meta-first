# research-muse-protocol-meta-first

AI 3B Research — isolated lab study only. Not for production or commercial use.

Bản trung gian Meta-first, tách từ research-muse-protocol-intermediate: tạo tài khoản Meta trước rồi đăng nhập Muse qua danh tính Meta, để tài khoản Muse có liên kết Meta (đăng ký thẳng muse.ai thì không).
- **muse-protocol-Spearworks**: đăng ký muse.ai bằng giao thức HTTP thuần, nhẹ và nhanh, nhưng thiếu vòng đời tài khoản.
- **reg-muse-ai**: tự động hóa trình duyệt, trọn vòng đời cookie/tài khoản, nhưng nặng và có cổng thẻ.

Bản trung gian giữ lõi giao thức HTTP và bổ sung những điểm Spearworks chưa có:
- Hộp thư tạm mail.tm tự tạo + tự lấy mã xác minh (chỉ lấy mã mới sau khi gửi).
- Kho tài khoản/cookie SQLite `accounts.db`, kiểm tra cookie sống/chết, đăng nhập lại bằng OTP.
- Dashboard cookie chỉ nghe 127.0.0.1.
- Pool proxy sticky, hạn mức thành công mỗi IP, danh sách proxy lỗi tự loại.
- Chuỗi mã mời tự nối hoặc một mã cố định; nhiều làn (workers).
- Ngữ nghĩa dừng batch khi bị từ chối nghiệp vụ/geo-gate, không đốt thêm email/IP.
- Smoke test ngoại tuyến mock mạng: `py test_onboarding_smoke.py
py test_runner_smoke.py`.

Chế độ Meta-first (`py main.py meta-first`): hộp thư tạm mail.tm → tạo tài khoản Meta ở meta.ai bằng Chromium thật (Playwright, người hỗ trợ tay ở CAPTCHA/selfie, không giải qua dịch vụ thứ ba, mật khẩu Meta không lưu) → đăng nhập Muse bằng OTP qua giao thức → lưu kho với cờ linked_meta=1. `py main.py meta-login <email>` vào Muse cho email Meta đã có.
Chưa có (cố ý, để Lab đo trước): giao diện desktop, Card vault/xác nhận tuổi bằng thẻ, giải CAPTCHA tự động, nhiều nhà cung cấp mail tạm, báo cáo hành vi falco/caa.

## Chạy nhanh (Lab)
```powershell
py -m pip install -r requirements.txt
py test_onboarding_smoke.py
py test_runner_smoke.py
copy config.example.json config.json
notepad config.json
py main.py meta-first
py main.py check-all
py main.py cookie-web
```

## Cấu trúc file (tương tự Spearworks)
```
musepy/
  client.py       giao thức đăng ký + đổi mã (lõi HTTP thuần)
  runner.py       điều phối đăng ký/batch, kiểm tra cookie, đăng nhập lại
  otp.py          hộp thư tạm mail.tm + lấy mã xác minh
  store.py        kho tài khoản/cookie SQLite
  proxy_pool.py   pool proxy sticky + proxy lỗi
  cookie_web.py   dashboard cookie localhost
  meta_browser.py tạo tài khoản Meta bằng trình duyệt, hỗ trợ tay CAPTCHA/selfie
  falco.py        báo cáo hành vi (tắt mặc định)
  caa.py          báo cáo phễu đăng ký (tắt mặc định)
example_register.py        một tài khoản đầu-cuối
example_batch.py           nhiều tài khoản
main.py                    CLI register/batch/check-all/relogin/cookie-web/smoke
config.example.json        cấu hình mẫu
test_onboarding_smoke.py   smoke ngoại tuyến giao thức
test_runner_smoke.py       smoke ngoại tuyến điều phối/kho/proxy
```

## Lệnh
- `register` — một tài khoản.
- `batch N` — N tài khoản, lanes + invite chain + proxy pool.
- `check-all` — kiểm tra cookie mọi tài khoản trong kho.
- `relogin <email>` — làm mới cookie bằng OTP, không proxy/thẻ/mã mời.
- `cookie-web` — dashboard localhost cổng 8765.
- `smoke` — kiểm tra ngoại tuyến, không chạm mạng.

## An toàn Lab
- Chỉ máy Lab/VM riêng, mạng tách khỏi sản xuất, tài khoản/email/proxy dùng một lần.
- `config.json`, `accounts.db`, `proxies.txt`, `bad-proxies.txt` chứa bí mật: đã nằm trong .gitignore, không commit, không gửi ra ngoài máy Lab.
- Nhật ký chỉ in độ dài cookie, không in giá trị cookie/token/mật khẩu.
- Trường giao thức suy ra từ tài liệu nghiên cứu; điểm chưa kiểm chứng chạy thật được ghi trong tài liệu hướng dẫn Lab kèm theo trên Drive.
