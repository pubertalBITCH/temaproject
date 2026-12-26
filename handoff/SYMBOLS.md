# SYMBOLS.md ? AST-?????????? ???? ????????? (`python core/repo_index.py`)
??????: `????:???? ? ??????????; Class(m1,m2); func(a,b)`. ??? ????????? ????????.
????: C=core. ????????? .venv, __pycache__, tests.

## C — core/*.py
- C:__init__ — Пакет core — системные скрипты temaproject.
- C:auto_backup — Умный бэкап ВЕКТОРА: SHA-256, ротация, Git Auto-Sync…;get_project_hash(root_dir,exclude_dirs);iter_project_files();generate_repo_map(root_dir);run_git(args,cwd,timeout);iter_nested_repos(root_dir);send_showcase_notice(text,*,urlopen,env_get);update_showcase_counter(root_dir,*,path,git_runner,notifier,now);sync_repo(repo,message);sync_nested_repos(message,root_dir);cleanup_old_backups();git_sync();cleanup_stale_project_users();check_core_updates();main()
- C:config — Загрузка конфигурации и секретов из .env.;get(name,default);get_bool(name,default);get_int(name,default)
- C:deploy — Универсальный безопасный скрипт деплоя core/deploy.p…;run_cmd(cmd,env,timeout);deploy(dry_run);main(argv)
- C:healthcheck — Лёгкая самодиагностика экосистемы ВЕКТОРА: env, ffmp…;check_env_file(root);check_env_keys();check_ffmpeg();check_disk(root);check_git(root);check_port();check_update(root);checks(root);format_report(items);main(argv)
- C:new_project — Генератор новых проектов ВЕКТОРА: код, тесты и ленив…;create_project(name,root);main(argv)
- C:push — Кроссплатформенный пуш ВЕКТОРА: тесты → бейджи → кар…;run(cmd,*,check,timeout);collect_test_counts();update_test_badges(counts);collect_symbol_counts(symbols_path);update_symbol_badges(symbols_path);parse_repo_about(readme_path);sync_repo_about(repo_dir);sync_all_repo_about();main(argv)
- C:repo_index — Сверхбыстрый AST-индексатор символов ВЕКТОРА: одна с…;summarize_file(path,root);build_index(root);generate_symbols(root);main(root)
- C:run_tests — Единый быстрый раннер всех тестов ВЕКТОРА.;run_suite(name,rel_path);main(argv)
- C:session_log — Кольцевой журнал сессий для эстафеты чатов (FIFO, 10…;Entry(from_text,to_markdown);sanitize_text(text,*,extra_secrets);read_entries(path);render_log(entries);write_log(entries,path);append_entry(*,project,prompt,result,files,status,ts,path,sanitize);log_push_event(*,root,message,status,path);sanitize_file(src,dst);main(argv)
- C:setup — Первичная настройка ВЕКТОРА: .env из .env.example и …;normalize_mode(value);setup(mode,root);main(argv,root)
- C:sync_directives — без описания
- C:telemetry — Анонимный учёт установок и обновлений ВЕКТОРА.;normalize_mode(value);state_path(root);core_version(root);record(event,root,*,install_id,mode,version,now);summary(root,now,current_version)
- C:update — Безопасное обновление ядра ВЕКТОРА с изоляцией польз…;UpdateError();resolve_mode(value);collect_local(root);collect_upstream(root,url);check(root,*,mode,url);state_path(root);read_status(root);write_status(info,root);set_update_notice(root,message);apply_update(info,root,*,quiet);scheduled_check(root,*,now,mode,url);main(argv,root,mode,url)
