#!/usr/bin/env bash
# ai-dev-toolkit / Ubuntu 24.04. Run from the directory containing sandbox.sh.
# No argument: diagnostics only. --apply: install if needed and persist on success.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077
die(){ echo "停止: $*" >&2; exit 1; }
case "$*" in
  ""|--check) apply=0 ;;
  --apply) apply=1 ;;
  *) echo 'bash fix-sandbox.sh [--check|--apply]' >&2; exit 2 ;;
esac
(( EUID != 0 )) || die 'sudo を付けず一般ユーザーで起動してください'
[[ -f sandbox.sh && ! -L sandbox.sh && -O sandbox.sh ]] || die '自分の sandbox.sh がある ai-dev-toolkit で実行してください'
. /etc/os-release
echo "$PRETTY_NAME"
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || die 'Ubuntu 24.04 専用です'
[[ -x /usr/bin/bwrap && -x /usr/bin/python3 ]] || die 'bubblewrap と python3 が必要です'
bwrap --version
key=/proc/sys/kernel/apparmor_restrict_unprivileged_userns
[[ -r $key && $(<"$key") == 1 ]] || die '想定した AppArmor 設定と異なります。設定変更は行いません'
echo 'apparmor_restrict_unprivileged_userns=1'
src=/usr/share/apparmor/extra-profiles/bwrap-userns-restrict
dst=/etc/apparmor.d/bwrap-userns-restrict
admin(){ (cd / && sudo -- "$@"); }
tmp=$(mktemp -d ./.sandbox-setup.XXXXXXXX)
loaded=0 linked=0 done_ok=0
cleanup(){
 local status=$?
 trap - EXIT
 set +e
 if (( ! done_ok )); then
   if (( linked )) && [[ $(readlink "$dst") == "$src" ]]; then
     admin unlink "$dst" || echo "要確認: $dst のリンクが残っています" >&2
   fi
   if (( loaded )); then
     admin apparmor_parser -R "$src" || echo 'プロファイル解除失敗。再起動後に確認してください' >&2
   fi
 fi
 rm -rf -- "$tmp"
 exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP
cp -p sandbox.sh "$tmp/orig"
sed 's/unshare -Urn bwrap /bwrap --unshare-user --unshare-net /' "$tmp/orig" > "$tmp/new"
grep -Fq 'bwrap --unshare-user --unshare-net ' "$tmp/new" || die '対象の起動行が見つかりません'
bash -n "$tmp/new"
probe(){
 local rc=0
 bash "$tmp/new" --check >"$tmp/log" 2>&1 || rc=$?
 cat "$tmp/log"
 [[ $rc == 0 && $(grep -c '^PASS ' "$tmp/log") == 5 ]]
}
check_conflicts(){
 local file
 for file in /etc/apparmor.d/*bwrap* /etc/apparmor.d/disable/*bwrap*; do
   if [[ -e $file || -L $file ]]; then die "既存のプロファイルを保護します: $file"; fi
 done
 for file in /etc/apparmor.d/*; do
   [[ -f $file && -r $file ]] || continue
   if grep -Eq '^[[:space:]]*[^#[:space:]].*(/usr/bin/bwrap|/bin/bwrap|profile[[:space:]]+bwrap)' "$file"; then
     die "bwrap 関連の設定があります: $file"
   fi
 done
}
echo 'Bubblewrap 直接起動を一般権限で検査中'
if ! probe; then
 grep -Eq 'bwrap:.*(RTM_NEWADDR|loopback|uid map|namespace|[Pp]ermission denied|[Oo]peration not permitted)' "$tmp/log" || die '想定外のエラーです'
 check_conflicts
 (( apply )) || die '診断のみ。修正するには --apply を指定してください'
 if [[ ! -f $src ]]; then
   echo 'Ubuntu の apparmor-profiles を導入します。このパッケージは検査失敗時も残ります。'
   admin apt-get update
   admin apt-get install --no-install-recommends apparmor-profiles
 fi
 [[ -f $src && ! -L $src ]] || die "Ubuntu 提供ファイルがありません: $src"
 dpkg-query -S "$src" | grep -q '^apparmor-profiles:' || die '提供元を確認できません'
 check_conflicts
 echo 'Ubuntu 提供プロファイルを一時追加します'
 admin apparmor_parser -Q -T "$src"
 admin apparmor_parser -a -T "$src" || die '追加できません。既存の読み込み済み設定は置換しません'
 loaded=1
 probe || die '再検査失敗。今回の追加を取り消します'
fi
if (( ! apply )); then echo '診断成功。変更の保存には --apply を指定してください'; exit 0; fi
cmp -s sandbox.sh "$tmp/orig" || die '作業中に sandbox.sh が変更されました'
if (( loaded )); then
 admin ln -sT "$src" "$dst"
 linked=1
fi
if ! cmp -s "$tmp/new" "$tmp/orig"; then
 backup=$(mktemp ./sandbox.sh.bak.XXXXXXXX)
 cp -p "$tmp/orig" "$backup"
 chmod --reference="$tmp/orig" "$tmp/new"
 echo "元のスクリプト: $backup"
 mv -T "$tmp/new" sandbox.sh
fi
done_ok=1
echo '完了: 5項目 PASS。bash sandbox.sh --check で再確認できます。'
if (( linked )); then echo "再起動用の設定を追加しました: $dst"; fi
