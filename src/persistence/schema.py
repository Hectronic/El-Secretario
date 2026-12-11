# Copyright (C) 2026 Héctor Álvarez López <hectoralvarez.me>
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.


from __future__ import annotations




from .base import RepositoryBase

class SchemaManager(RepositoryBase):
    def init_db(self) -> None:
        """Initialize the database and create the table if it doesn't exist."""
        import logging
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    filename TEXT,
                    duration REAL,
                    transcription TEXT,
                    recording_notes TEXT,
                    title TEXT,
                    tags TEXT,
                    summary TEXT,
                    cleaned_text TEXT,
                    is_favorite INTEGER DEFAULT 0,
                    is_diarized INTEGER DEFAULT 0,
                    diarization_warning TEXT,
                    transcription_model TEXT,
                    processing_attempts INTEGER DEFAULT 0,
                    last_error TEXT,
                    type TEXT DEFAULT 'recording'
                )
            ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chat_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT,
                        collection TEXT,
                        messages TEXT,
                        filter_date TEXT,
                        filter_tags TEXT,
                        context_data TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS transcription_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        model_name TEXT,
                        audio_duration REAL,
                        audio_size_bytes INTEGER,
                        transcription_time_seconds REAL,
                        record_id INTEGER,
                        FOREIGN KEY(record_id) REFERENCES records(id)
                    )
                ''')

                # Daily summaries table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS daily_summaries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        tags_filter TEXT,
                        generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(date, tags_filter)
                    )
                ''')

                # Weekly summaries table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS weekly_summaries (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        week_start TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        tags_filter TEXT,
                        generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(week_start, tags_filter)
                    )
                ''')

                # Tasks table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        record_id INTEGER,
                        day_date TEXT,
                        week_start TEXT NOT NULL,
                        content TEXT NOT NULL,
                        task_origin TEXT,
                        is_ai_generated INTEGER DEFAULT 0,
                        notes TEXT,
                        tags TEXT,
                        is_completed INTEGER DEFAULT 0,
                        completed_at DATETIME,
                        custom_order REAL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY(record_id) REFERENCES records(id) ON DELETE CASCADE,
                        CHECK(record_id IS NULL OR day_date IS NOT NULL),
                        CHECK(day_date IS NULL OR week_start IS NOT NULL)
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS rag_index_status (
                        source_id TEXT PRIMARY KEY,
                        content_fingerprint TEXT,
                        status TEXT,
                        indexed_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS summary_queue_jobs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        record_id INTEGER,
                        task_type TEXT,
                        payload TEXT,
                        status TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS pomodoros (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        tags TEXT NOT NULL DEFAULT '[]',
                        state TEXT NOT NULL CHECK(state IN ('running', 'paused', 'completed', 'cancelled')),
                        started_at TEXT NOT NULL,
                        ended_at TEXT,
                        planned_seconds INTEGER NOT NULL CHECK(planned_seconds > 0),
                        elapsed_seconds REAL NOT NULL DEFAULT 0,
                        run_started_at TEXT,
                        outcome TEXT,
                        is_favorite INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                cursor.execute('''
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_pomodoros_one_active
                    ON pomodoros ((1)) WHERE state IN ('running', 'paused')
                ''')
                cursor.execute("PRAGMA table_info(pomodoros)")
                if "is_favorite" not in {column[1] for column in cursor.fetchall()}:
                    cursor.execute("ALTER TABLE pomodoros ADD COLUMN is_favorite INTEGER NOT NULL DEFAULT 0")
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS productivity_notes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        kind TEXT NOT NULL CHECK(kind IN ('text', 'audio')),
                        title TEXT NOT NULL,
                        body TEXT,
                        audio_ref TEXT,
                        duration_seconds REAL,
                        transcription TEXT,
                        tags TEXT NOT NULL DEFAULT '[]',
                        pomodoro_id INTEGER REFERENCES pomodoros(id) ON DELETE SET NULL,
                        captured_at TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS timeline_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_type TEXT NOT NULL,
                        source_id INTEGER NOT NULL,
                        parent_source_id INTEGER,
                        occurred_at TEXT NOT NULL,
                        title_snapshot TEXT NOT NULL,
                        tags_snapshot TEXT NOT NULL DEFAULT '[]',
                        metadata TEXT NOT NULL DEFAULT '{}',
                        UNIQUE(event_type, source_id)
                    )
                ''')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_timeline_occurred ON timeline_events(occurred_at DESC, id DESC)')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS pomodoro_breaks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        kind TEXT NOT NULL CHECK(kind IN ('short', 'long')),
                        state TEXT NOT NULL CHECK(state IN ('running', 'paused', 'completed', 'cancelled')),
                        started_at TEXT NOT NULL,
                        ended_at TEXT,
                        planned_seconds INTEGER NOT NULL CHECK(planned_seconds > 0),
                        elapsed_seconds REAL NOT NULL DEFAULT 0,
                        run_started_at TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS recurring_meetings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        tags TEXT NOT NULL DEFAULT '[]',
                        timezone TEXT NOT NULL,
                        local_start_time TEXT NOT NULL,
                        expected_duration_seconds INTEGER NOT NULL CHECK(expected_duration_seconds > 0),
                        reminder_lead_seconds INTEGER NOT NULL DEFAULT 600 CHECK(reminder_lead_seconds >= 0),
                        recurrence_kind TEXT NOT NULL CHECK(recurrence_kind IN ('daily','weekly','monthly')),
                        recurrence_payload TEXT NOT NULL,
                        starts_on TEXT NOT NULL,
                        ends_on TEXT,
                        occurrence_limit INTEGER,
                        enabled INTEGER NOT NULL DEFAULT 1,
                        archived INTEGER NOT NULL DEFAULT 0,
                        last_materialized_at TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS meeting_occurrences (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        recurring_meeting_id INTEGER NOT NULL REFERENCES recurring_meetings(id),
                        title_snapshot TEXT NOT NULL,
                        tags_snapshot TEXT NOT NULL DEFAULT '[]',
                        timezone_snapshot TEXT NOT NULL,
                        expected_duration_snapshot INTEGER NOT NULL,
                        scheduled_at_utc TEXT NOT NULL,
                        scheduled_local TEXT NOT NULL,
                        state TEXT NOT NULL CHECK(state IN ('scheduled','notified','snoozed','dismissed','missed','started','completed','cancelled')),
                        reminder_at_utc TEXT NOT NULL,
                        snoozed_until_utc TEXT,
                        notification_revision INTEGER NOT NULL DEFAULT 0,
                        recording_id INTEGER,
                        cancellation_reason TEXT,
                        catch_up_offered INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        UNIQUE(recurring_meeting_id, scheduled_at_utc),
                        UNIQUE(recurring_meeting_id, scheduled_local)
                    )
                ''')
                cursor.execute("PRAGMA table_info(recurring_meetings)")
                meeting_columns = {column[1] for column in cursor.fetchall()}
                if "last_materialized_at" not in meeting_columns:
                    cursor.execute("ALTER TABLE recurring_meetings ADD COLUMN last_materialized_at TEXT")
                cursor.execute("PRAGMA table_info(meeting_occurrences)")
                occurrence_columns = {column[1] for column in cursor.fetchall()}
                if "cancellation_reason" not in occurrence_columns:
                    cursor.execute("ALTER TABLE meeting_occurrences ADD COLUMN cancellation_reason TEXT")
                for column_name, declaration in (
                    ("title_snapshot", "TEXT NOT NULL DEFAULT ''"),
                    ("tags_snapshot", "TEXT NOT NULL DEFAULT '[]'"),
                    ("timezone_snapshot", "TEXT NOT NULL DEFAULT 'UTC'"),
                    ("expected_duration_snapshot", "INTEGER NOT NULL DEFAULT 3600"),
                ):
                    if column_name not in occurrence_columns:
                        cursor.execute(f"ALTER TABLE meeting_occurrences ADD COLUMN {column_name} {declaration}")
                if "title_snapshot" not in occurrence_columns:
                    cursor.execute("""UPDATE meeting_occurrences SET
                        title_snapshot=(SELECT title FROM recurring_meetings WHERE id=recurring_meeting_id),
                        tags_snapshot=(SELECT tags FROM recurring_meetings WHERE id=recurring_meeting_id),
                        timezone_snapshot=(SELECT timezone FROM recurring_meetings WHERE id=recurring_meeting_id),
                        expected_duration_snapshot=(SELECT expected_duration_seconds FROM recurring_meetings WHERE id=recurring_meeting_id)""")
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_meeting_occurrences_due ON meeting_occurrences(state, reminder_at_utc, scheduled_at_utc)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_meeting_occurrences_template ON meeting_occurrences(recurring_meeting_id, scheduled_at_utc)')
                cursor.execute('''
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_breaks_one_active
                    ON pomodoro_breaks ((1)) WHERE state IN ('running', 'paused')
                ''')

                # Migration: Add columns if they don't exist
                cursor.execute("PRAGMA table_info(records)")
                columns = [column[1] for column in cursor.fetchall()]

                if 'title' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN title TEXT')
                if 'recording_notes' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN recording_notes TEXT')
                if 'summary' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN summary TEXT')
                if 'cleaned_text' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN cleaned_text TEXT')
                if 'is_favorite' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN is_favorite INTEGER DEFAULT 0')
                if 'is_diarized' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN is_diarized INTEGER DEFAULT 0')
                if 'diarization_warning' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN diarization_warning TEXT')
                if 'transcription_model' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN transcription_model TEXT')
                if 'processing_attempts' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN processing_attempts INTEGER DEFAULT 0')
                if 'last_error' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN last_error TEXT')
                if 'type' not in columns:
                    cursor.execute("ALTER TABLE records ADD COLUMN type TEXT DEFAULT 'recording'")
                if 'meeting_occurrence_id' not in columns:
                    cursor.execute('ALTER TABLE records ADD COLUMN meeting_occurrence_id INTEGER')

                # Migration for chat_sessions
                cursor.execute("PRAGMA table_info(chat_sessions)")
                chat_columns = [column[1] for column in cursor.fetchall()]
                if 'filter_date' not in chat_columns:
                    cursor.execute('ALTER TABLE chat_sessions ADD COLUMN filter_date TEXT')
                if 'filter_tags' not in chat_columns:
                    cursor.execute('ALTER TABLE chat_sessions ADD COLUMN filter_tags TEXT')
                if 'context_data' not in chat_columns:
                    cursor.execute('ALTER TABLE chat_sessions ADD COLUMN context_data TEXT')

                # Migration for tasks
                cursor.execute("PRAGMA table_info(tasks)")
                task_info = cursor.fetchall()
                task_columns = {col[1]: col for col in task_info}

                # Rebuild old tasks schema where record_id is required.
                # New model: task can belong to week only, day+week, or record+day+week.
                if "record_id" in task_columns and int(task_columns["record_id"][3]) == 1:
                    cursor.execute("DROP TABLE IF EXISTS tasks_new")
                    cursor.execute('''
                        CREATE TABLE tasks_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            record_id INTEGER,
                            day_date TEXT,
                            week_start TEXT NOT NULL,
                            content TEXT NOT NULL,
                            task_origin TEXT,
                            is_ai_generated INTEGER DEFAULT 0,
                            notes TEXT,
                            tags TEXT,
                            is_completed INTEGER DEFAULT 0,
                            completed_at DATETIME,
                            custom_order REAL,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY(record_id) REFERENCES records(id) ON DELETE CASCADE,
                            CHECK(record_id IS NULL OR day_date IS NOT NULL),
                            CHECK(day_date IS NULL OR week_start IS NOT NULL)
                        )
                    ''')
                    cursor.execute('''
                        INSERT INTO tasks_new (
                            id, record_id, day_date, week_start, content, task_origin, is_ai_generated, notes, tags, is_completed, completed_at, custom_order, created_at
                        )
                        SELECT
                            t.id,
                            CASE WHEN r.id IS NULL THEN NULL ELSE t.record_id END,
                            COALESCE(date(r.created_at), date(t.created_at)),
                            COALESCE(date(r.created_at, 'weekday 0'), date(t.created_at, 'weekday 0'), date('now', 'weekday 0')),
                            t.content,
                            NULL,
                            0,
                            NULL,
                            t.tags,
                            t.is_completed,
                            NULL,
                            NULL,
                            t.created_at
                        FROM tasks t
                        LEFT JOIN records r ON r.id = t.record_id
                    ''')
                    cursor.execute('DROP TABLE tasks')
                    cursor.execute('ALTER TABLE tasks_new RENAME TO tasks')
                    cursor.execute("PRAGMA table_info(tasks)")
                    task_info = cursor.fetchall()
                    task_columns = {col[1]: col for col in task_info}

                if "day_date" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN day_date TEXT')
                if "week_start" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN week_start TEXT')
                if "notes" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN notes TEXT')
                if "task_origin" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN task_origin TEXT')
                if "is_ai_generated" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN is_ai_generated INTEGER DEFAULT 0')
                if "completed_at" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN completed_at DATETIME')
                if "custom_order" not in task_columns:
                    cursor.execute('ALTER TABLE tasks ADD COLUMN custom_order REAL')

                # Backfill day/week context from associated recordings.
                cursor.execute('''
                    UPDATE tasks
                    SET
                        day_date = COALESCE(
                            day_date,
                            (SELECT date(r.created_at) FROM records r WHERE r.id = tasks.record_id)
                        ),
                        week_start = COALESCE(
                            week_start,
                            (SELECT date(r.created_at, 'weekday 0') FROM records r WHERE r.id = tasks.record_id)
                        )
                    WHERE record_id IS NOT NULL
                ''')

                # Ensure day tasks have a week value.
                cursor.execute('''
                    UPDATE tasks
                    SET week_start = date(day_date, 'weekday 0')
                    WHERE day_date IS NOT NULL AND (week_start IS NULL OR week_start = '')
                ''')

                # Absolute safety fallback: never leave week_start empty after migration.
                cursor.execute('''
                    UPDATE tasks
                    SET week_start = COALESCE(
                        week_start,
                        CASE
                            WHEN day_date IS NOT NULL THEN date(day_date, 'weekday 0')
                            ELSE date(created_at, 'weekday 0')
                        END
                    )
                    WHERE week_start IS NULL OR week_start = ''
                ''')

                # Migration: Update existing summaries to have 23:59:59 timestamp
                # Ensures they appear after recordings for the day when sorted by time (if applicable)
                # or just meets user requirement.
                cursor.execute("UPDATE daily_summaries SET generated_at = date || ' 23:59:59' WHERE generated_at NOT LIKE '%23:59:59'")

                # Migration: Update existing weekly summaries from Monday to Sunday
                # strftime('%w', week_start) returns '1' for Monday.
                cursor.execute("UPDATE weekly_summaries SET week_start = date(week_start, '+6 days') WHERE strftime('%w', week_start) = '1'")

                cursor.execute("UPDATE weekly_summaries SET generated_at = week_start || ' 23:59:59' WHERE generated_at NOT LIKE '%23:59:59'")

                # Performance indexes for common filters/sorts.
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_records_created_at ON records(created_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_records_date ON records(date(created_at))")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_records_is_favorite ON records(is_favorite)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_records_is_diarized ON records(is_diarized)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_sessions_created_at ON chat_sessions(created_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_is_completed_created_at ON tasks(is_completed, created_at DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_custom_order ON tasks(custom_order)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_completed_at ON tasks(completed_at)")

                conn.commit()
            logging.info(f"Database initialized: {self.db_name}")
        except Exception as e:
            logging.critical(f"Database initialization failed: {e}", exc_info=True)
            raise
