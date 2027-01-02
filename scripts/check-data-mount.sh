#!/usr/bin/env bash
# check-data-mount.sh — เฝ้า HDD 1TB (LABEL=DATA) ที่ต้อง mount อยู่ที่ /data
# บริบท: 2027-01-02 ไฟตกทำให้ดิสก์หลุด และ fstab ใช้ nofail → เครื่องบูตต่อเงียบๆ
# โดยไม่มี /data (git DB, venvs, projects หายไปทั้งหมดจนกว่าจะ mount คืน)
#
# ใช้: cron ทุก 5 นาที หรือ systemd timer:
#   */5 * * * * /home/drsolodev/.local/share/opencode/worktree/2b5bf4/playful-orchid/scripts/check-data-mount.sh
# ปิด: ลบบรรทัด cron นั้น (สคริปต์นี้ไม่แก้อะไรนอกจากการ mount คืน)
set -u
UUID=f8ccc31e-1231-4bb1-8d13-a59e322b4abf
DEV=/dev/disk/by-uuid/$UUID
LOG_DIR="$HOME/.opencode/logs"
LOG="$LOG_DIR/data-mount-check.log"
mkdir -p "$LOG_DIR"
log() { echo "$(date -Is) $*" >> "$LOG"; }

if findmnt -rn /data >/dev/null 2>&1; then
  exit 0   # ปกติ
fi

log "WARN /data NOT mounted (power loss? disk dropped?) - attempting remount of $DEV"
if [ -b "$DEV" ] && udisksctl mount -b "$DEV" >>"$LOG" 2>&1; then
  log "OK /data remounted"
  command -v notify-send >/dev/null && notify-send "💾 /data กลับมาแล้ว" "HDD 1TB ถูก mount คืนอัตโนมัติ" || true
  exit 0
fi

log "ERROR remount failed - disk missing or busy"
command -v notify-send >/dev/null && notify-send "⚠️ /data หาย!" "HDD 1TB ไม่ได้ mount และ mount คืนไม่สำเร็จ - ตรวจสาย/ไฟเลี้ยง" || true
exit 1
