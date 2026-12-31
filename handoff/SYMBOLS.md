# SYMBOLS.md ? AST-?????????? ???? ????????? (`python core/repo_index.py`)
??????: `????:???? ? ??????????; Class(m1,m2); func(a,b)`. ??? ????????? ????????.
????: C=core. ????????? .venv, __pycache__, tests.

## C — core/*.py
- C:__init__ — Пакет core — системные скрипты temaproject.
- C:auto_backup — Умный бэкап ВЕКТОРА: SHA-256, ротация, Git Auto-Sync…;get_project_hash(root_dir,exclude_dirs);iter_project_files();generate_repo_map(root_dir);run_git(args,cwd,timeout);iter_nested_repos(root_dir);send_showcase_notice(text,*,urlopen,env_get);update_showcase_counter(root_dir,*,path,git_runner,notifier,now);sync_repo(repo,message);sync_nested_repos(message,root_dir);cleanup_old_backups();git_sync();cleanup_stale_project_users();check_core_updates();main()
- C:autopilot — Автопилот-конвейер «Змейка» KOSMODROM (СЭР ВИЖН v2.0…;TodoItem();parse_master_todo(todo_path);next_pending_batch(todo_path,max_green);mark_task_done(task_id,todo_path);rollback_files(files,root);refill_from_backlog(todo_path,backlog_path,limit);main()
- C:cockpit — Единый CLI-пульт управления империей KOSMODROM (СЭР …;check_local_port(port,host,timeout);get_todo_progress(todo_path);get_router_top_models(db_path,limit);find_weak_models(models,min_requests,min_rate);render_cockpit_report(root);tune_opencode_router(root);main(argv)
- C:config — Загрузка конфигурации и секретов из .env.;get(name,default);get_bool(name,default);get_int(name,default)
- C:deploy — Универсальный безопасный скрипт деплоя core/deploy.p…;run_cmd(cmd,env,timeout);deploy(dry_run);main(argv)
- C:github_radar — GitHub R&D-радар и поисковик скиллов KOSMODROM (СЭР …;RepoHit();rank_github_items(items,min_stars,limit);search_github_solutions(query,*,min_stars,limit,timeout);format_radar_markdown(query,hits);main(argv)
- C:healthcheck — Лёгкая самодиагностика экосистемы ВЕКТОРА: env, ffmp…;check_env_file(root);check_env_keys();check_ffmpeg();check_disk(root);check_git(root);check_port();check_update(root);checks(root);format_report(items);main(argv)
- C:new_project — Генератор новых проектов ВЕКТОРА: код, тесты и ленив…;run_zero_phase_radar(query);create_project(name,root);main(argv)
- C:nightly_sweeper — Ночной автономный патруль KOSMODROM (Nightly Sweeper…;run_nightly()
- C:orchestrator — Автономный диспетчер параллельных потоков KOSMODROM …;WorkCard();validate_file_locks(cards);prepare_worktrees(cards,root);run_parallel_batch(cards,root,max_workers,cleanup);main()
- C:push — Кроссплатформенный пуш ВЕКТОРА: тесты → бейджи → кар…;run(cmd,*,check,timeout);collect_test_counts();update_test_badges(counts);collect_symbol_counts(symbols_path);update_symbol_badges(symbols_path);parse_repo_about(readme_path);sync_repo_about(repo_dir);sync_all_repo_about();main(argv)
- C:release_doctor — Единый диагност здоровья и целостности империи KOSMO…;check_port(port,host,timeout);check_sqlite_integrity(db_path);check_hot_cache_health(cache_path);run_diagnostics(root);copy_orbita_userscript(root);main(argv)
- C:repo_index — Сверхбыстрый AST-индексатор символов ВЕКТОРА: одна с…;summarize_file(path,root);build_index(root);generate_symbols(root);main(root)
- C:run_tests — Единый быстрый раннер всех тестов ВЕКТОРА.;run_suite(name,rel_path);main(argv)
- C:session_log — Кольцевой журнал сессий для эстафеты чатов (FIFO, 10…;Entry(from_text,to_markdown);sanitize_text(text,*,extra_secrets);read_entries(path);render_log(entries);write_log(entries,path);append_entry(*,project,prompt,result,files,status,ts,path,sanitize);log_push_event(*,root,message,status,path);sanitize_file(src,dst);main(argv)
- C:setup — Первичная настройка ВЕКТОРА: .env из .env.example и …;normalize_mode(value);setup(mode,root);main(argv,root)
- C:sync_directives — без описания
- C:sync_symbols — без описания;parse_file(py_path);main()
- C:telemetry — Анонимный учёт установок и обновлений ВЕКТОРА.;normalize_mode(value);state_path(root);core_version(root);record(event,root,*,install_id,mode,version,now);summary(root,now,current_version)
- C:update — Безопасное обновление ядра ВЕКТОРА с изоляцией польз…;UpdateError();resolve_mode(value);collect_local(root);collect_upstream(root,url);check(root,*,mode,url);state_path(root);read_status(root);write_status(info,root);set_update_notice(root,message);apply_update(info,root,*,quiet);scheduled_check(root,*,now,mode,url);main(argv,root,mode,url)
