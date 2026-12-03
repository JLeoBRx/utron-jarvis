-- Esquema do banco do Jarvis (versão 7), extraído executando as migrações do próprio Jarvis num banco vazio
-- (docs/kobi/dados/jarvis_esquema_v7.json). Usado só para montar bancos de ensaio da importação.
CREATE TABLE activity (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL, origin TEXT NOT NULL, title TEXT NOT NULL,
            input TEXT NOT NULL DEFAULT '', state TEXT NOT NULL,
            result TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
            parent TEXT NOT NULL DEFAULT '', ref TEXT NOT NULL DEFAULT '',
            detail TEXT NOT NULL DEFAULT '{}',
            started_at REAL NOT NULL, updated_at REAL NOT NULL, finished_at REAL);
CREATE TABLE audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL,
            verified INTEGER, created_at REAL NOT NULL);
CREATE TABLE automations (
            name TEXT PRIMARY KEY,
            trigger_text TEXT NOT NULL UNIQUE,
            tool_name TEXT NOT NULL,
            arguments TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1);
CREATE TABLE creations (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            parent_id TEXT,
            data TEXT NOT NULL,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL);
CREATE TABLE episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            goal_id TEXT,
            summary TEXT NOT NULL,
            actions TEXT NOT NULL DEFAULT '[]',
            outcome TEXT NOT NULL DEFAULT '',
            success INTEGER,
            evidence TEXT NOT NULL DEFAULT '[]',
            context TEXT NOT NULL DEFAULT '{}',
            started_at REAL NOT NULL,
            finished_at REAL,
            importance REAL NOT NULL DEFAULT 0.5);
CREATE TABLE facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL UNIQUE,
            fact TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'user',
            confidence REAL NOT NULL DEFAULT 1.0,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            access_count INTEGER NOT NULL DEFAULT 0,
            last_access REAL);
CREATE TABLE goals (
            id TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            priority INTEGER NOT NULL DEFAULT 50,
            status TEXT NOT NULL,
            confidence REAL NOT NULL DEFAULT 0.0,
            risk TEXT NOT NULL DEFAULT 'low',
            source TEXT NOT NULL DEFAULT 'user',
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            tasks TEXT NOT NULL DEFAULT '[]',
            dependencies TEXT NOT NULL DEFAULT '[]',
            evidence TEXT NOT NULL DEFAULT '[]',
            result TEXT NOT NULL DEFAULT '',
            history TEXT NOT NULL DEFAULT '[]');
CREATE TABLE graph_edges (
            src TEXT NOT NULL, dst TEXT NOT NULL, type TEXT NOT NULL,
            weight REAL NOT NULL DEFAULT 0.2,
            use_count INTEGER NOT NULL DEFAULT 1,
            created_at REAL NOT NULL, last_used REAL NOT NULL,
            PRIMARY KEY (src, dst, type));
CREATE TABLE graph_nodes (
            id TEXT PRIMARY KEY,
            type TEXT NOT NULL,
            label TEXT NOT NULL,
            data TEXT NOT NULL DEFAULT '{}',
            strength REAL NOT NULL DEFAULT 0.3,
            use_count INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL,
            last_used REAL NOT NULL);
CREATE TABLE images (
            id TEXT PRIMARY KEY,
            concept_id TEXT,
            path TEXT NOT NULL,
            prompt TEXT NOT NULL,
            provider TEXT NOT NULL,
            created_at REAL NOT NULL);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE model_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            at REAL NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
            purpose TEXT NOT NULL DEFAULT '', target TEXT NOT NULL DEFAULT '',
            input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
            cost_usd REAL, seconds REAL NOT NULL DEFAULT 0, ok INTEGER NOT NULL DEFAULT 1,
            detail TEXT NOT NULL DEFAULT '');
CREATE TABLE network_devices (
            key TEXT PRIMARY KEY,
            ip TEXT NOT NULL, mac TEXT NOT NULL DEFAULT '', hostname TEXT NOT NULL DEFAULT '',
            vendor TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'unknown',
            status TEXT NOT NULL DEFAULT 'unknown',
            first_seen REAL NOT NULL, last_seen REAL NOT NULL, latency_ms REAL, alias TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', trusted INTEGER NOT NULL DEFAULT 0, ipv6 TEXT NOT NULL DEFAULT '[]', interface TEXT NOT NULL DEFAULT '', segment TEXT NOT NULL DEFAULT '', methods TEXT NOT NULL DEFAULT '[]', confidence REAL NOT NULL DEFAULT 0.0, missed_scans INTEGER NOT NULL DEFAULT 0, vendor_source TEXT NOT NULL DEFAULT '', extra TEXT NOT NULL DEFAULT '{}', last_check TEXT NOT NULL DEFAULT '{}');
CREATE TABLE noctario_ops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            at REAL NOT NULL, seq INTEGER, verb TEXT NOT NULL, args TEXT NOT NULL DEFAULT '{}',
            origin TEXT NOT NULL DEFAULT '', requested TEXT NOT NULL DEFAULT '', outcome TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '', latency_ms REAL, source TEXT NOT NULL DEFAULT 'robo');
CREATE TABLE noctario_runs (
            id TEXT PRIMARY KEY,
            started REAL NOT NULL, finished REAL, duration_s REAL,
            result TEXT NOT NULL, source TEXT NOT NULL,
            params TEXT NOT NULL DEFAULT '{}', crossings TEXT NOT NULL DEFAULT '[]',
            losses INTEGER NOT NULL DEFAULT 0, samples BLOB, summary TEXT NOT NULL DEFAULT '{}');
CREATE TABLE preferences (
            name TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE procedures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            trigger TEXT NOT NULL,
            steps TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'learned',
            success_count INTEGER NOT NULL DEFAULT 0,
            failure_count INTEGER NOT NULL DEFAULT 0,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at REAL NOT NULL,
            last_used REAL);
CREATE TABLE project_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'nota',
            text TEXT NOT NULL, data TEXT NOT NULL DEFAULT '{}',
            created REAL NOT NULL, source TEXT NOT NULL DEFAULT 'usuario');
CREATE TABLE sb_fired (
            reminder_id TEXT NOT NULL, occurrence TEXT NOT NULL, kind TEXT NOT NULL, fired_at REAL NOT NULL,
            PRIMARY KEY (reminder_id, occurrence, kind));
CREATE TABLE sb_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_id TEXT NOT NULL, at REAL NOT NULL, action TEXT NOT NULL,
            changes TEXT NOT NULL DEFAULT '{}', origin TEXT NOT NULL DEFAULT '');
CREATE TABLE sb_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            at REAL NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
            record_id TEXT, reminder_id TEXT, state TEXT NOT NULL DEFAULT 'new', silent INTEGER NOT NULL DEFAULT 0);
CREATE TABLE sb_records (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT NOT NULL UNIQUE,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'open',
            priority INTEGER NOT NULL DEFAULT 2,
            due_local TEXT NOT NULL DEFAULT '',
            due_at REAL,
            all_day INTEGER NOT NULL DEFAULT 0,
            end_local TEXT NOT NULL DEFAULT '',
            tz TEXT NOT NULL DEFAULT '',
            recurrence TEXT NOT NULL DEFAULT '',
            project_id TEXT,
            tags TEXT NOT NULL DEFAULT '[]',
            origin TEXT NOT NULL DEFAULT 'user',
            origin_detail TEXT NOT NULL DEFAULT '',
            confirmed INTEGER NOT NULL DEFAULT 1,
            confidence REAL NOT NULL DEFAULT 1.0,
            data TEXT NOT NULL DEFAULT '{}',
            search_text TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            completed_at REAL,
            archived_at REAL,
            deleted_at REAL);
CREATE TABLE sb_relations (
            src TEXT NOT NULL, dst TEXT NOT NULL, type TEXT NOT NULL, created_at REAL NOT NULL,
            PRIMARY KEY (src, dst, type));
CREATE TABLE sb_reminders (
            id TEXT PRIMARY KEY,
            record_id TEXT NOT NULL,
            at_local TEXT NOT NULL,
            tz TEXT NOT NULL DEFAULT '',
            next_at REAL NOT NULL,
            leads TEXT NOT NULL DEFAULT '[]',
            recurrence TEXT NOT NULL DEFAULT '',
            anchor_day INTEGER,
            status TEXT NOT NULL DEFAULT 'scheduled',
            snoozed_until REAL,
            repeats INTEGER NOT NULL DEFAULT 0,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            last_fired_at REAL,
            pinned INTEGER NOT NULL DEFAULT 0);
CREATE TABLE schema_version (version INTEGER NOT NULL);
CREATE TABLE session_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, note TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE tardis_tasks (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL, origin TEXT NOT NULL, input TEXT NOT NULL DEFAULT '{}',
            chain TEXT NOT NULL DEFAULT '[]', state TEXT NOT NULL,
            result TEXT, error TEXT,
            created REAL NOT NULL, started REAL, finished REAL, duration_ms INTEGER,
            log TEXT NOT NULL DEFAULT '[]', model TEXT NOT NULL DEFAULT '');
CREATE INDEX idx_activity_ref ON activity(ref);
CREATE INDEX idx_activity_started ON activity(started_at);
CREATE INDEX idx_creations_parent ON creations(parent_id);
CREATE INDEX idx_edges_dst ON graph_edges(dst);
CREATE INDEX idx_model_usage_at ON model_usage(at);
CREATE INDEX idx_net_status ON network_devices(status);
CREATE INDEX idx_noctario_ops_at ON noctario_ops(at);
CREATE INDEX idx_noctario_runs_started ON noctario_runs(started);
CREATE INDEX idx_nodes_type ON graph_nodes(type);
CREATE INDEX idx_project_notes ON project_notes(project, created);
CREATE INDEX idx_sb_deleted ON sb_records(deleted_at);
CREATE INDEX idx_sb_due ON sb_records(due_at);
CREATE INDEX idx_sb_hist_record ON sb_history(record_id);
CREATE INDEX idx_sb_kind_status ON sb_records(kind, status);
CREATE INDEX idx_sb_notif_at ON sb_notifications(at);
CREATE INDEX idx_sb_project ON sb_records(project_id);
CREATE INDEX idx_sb_rel_dst ON sb_relations(dst);
CREATE INDEX idx_sb_rem_next ON sb_reminders(status, next_at);
CREATE INDEX idx_sb_rem_record ON sb_reminders(record_id);
CREATE INDEX idx_sb_updated ON sb_records(updated_at);
CREATE INDEX idx_tardis_created ON tardis_tasks(created);
