"""Server administration: no default passwords, credentials never in arguments."""
import argparse
import getpass
import os
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description='Autumn shared server')
    parser.add_argument('--data-dir',type=Path,default=Path.home()/'Autumn'/'server')
    sub=parser.add_subparsers(dest='command',required=True)
    user=sub.add_parser('user',help='Create account or reset password/role and revoke existing sessions')
    user.add_argument('username'); user.add_argument('role',choices=['admin','receptionist','resident','consultant'])
    disable=sub.add_parser('disable'); disable.add_argument('username')
    sub.add_parser('users')
    serve=sub.add_parser('serve');serve.add_argument('--host',default='127.0.0.1');serve.add_argument('--port',default=8080,type=int)
    serve.add_argument('--local-http',action='store_true',help='For loopback testing ONLY; production requires HTTPS')
    args=parser.parse_args()
    if getattr(args,'local_http',False):
        if args.host not in ('127.0.0.1','localhost'): parser.error('--local-http requires a loopback host')
        os.environ['AUTUMN_LOCAL_HTTP']='1'
    os.environ['AUTUMN_DATA_DIR']=str(args.data_dir.resolve())
    import server
    server.init_auth()
    if args.command=='user':
        password=getpass.getpass('New password (at least 14 characters): ')
        if password!=getpass.getpass('Confirm password: '): parser.error('Passwords do not match')
        server.set_user(args.username,password,args.role);print('Account saved; existing sessions revoked.')
    elif args.command=='disable':
        with server.db.connect() as c:
            c.execute('UPDATE users SET active=0,generation=generation+1 WHERE username=?',(args.username,))
        print('Account disabled.')
    elif args.command=='users':
        for u in server.db.rows('SELECT username,role,active FROM users ORDER BY username'): print(u)
    else:
        from waitress import serve
        serve(server.create_app(),host=args.host,port=args.port,threads=8,max_request_body_size=21*1024*1024)

if __name__=='__main__': main()
