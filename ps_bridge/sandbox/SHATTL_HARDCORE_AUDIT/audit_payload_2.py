import subprocess,requests
cfg=dict(l.strip().split('=',1) for l in open('/opt/tg_control/.env') if '=' in l)
sh=lambda c:subprocess.run(c,shell=True)
def notify(m):
 n=cfg.get('NOTIFY','').strip()
 if not n:return
 if n.startswith('http'):
  try:requests.post(n,json={'content':m},timeout=8)
  except:pass
 elif ':' in n:
  t,c=n.split(':',1)
  for p in (None,{'https':'socks5h://127.0.0.1:10808'}):
   try:requests.post(f'https://telegram.org{t}/sendMessage',json={'chat_id':c,'text':m},proxies=p,timeout=8);break
   except:pass
sh('/usr/local/bin/vpn-transit-guard.sh')
eu,msk=cfg['IP_EUROPE'],cfg['IP_MOSCOW']
if sh(f'timeout 5 bash -c </dev/tcp/{eu}/443').returncode!=0:
 sh('conntrack -F && /usr/local/bin/vpn-transit-guard.sh')
 ok=sh(f'timeout 5 bash -c </dev/tcp/{eu}/443').returncode==0
 notify(f'SHATTL: мост {msk}->{eu} восстановлен' if ok else f'SHATTL ALARM: {eu}:443 down')