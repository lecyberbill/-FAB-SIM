-- FAB-SIM : schéma SQLite (source unique de vérité)
PRAGMA foreign_keys = ON;

-- 1. État global de la simulation
CREATE TABLE IF NOT EXISTS simulation_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    current_turn INTEGER NOT NULL DEFAULT 1,
    consecutive_overdraft_turns INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING', 'BANKRUPT', 'COMPLETED')),
    purchase_block_until_turn INTEGER NOT NULL DEFAULT 0,
    purchase_block_set_turn INTEGER NOT NULL DEFAULT 0
);

-- 2. Grand Livre Comptable (APPEND-ONLY : jamais d'UPDATE ni de DELETE)
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    category TEXT NOT NULL CHECK (category IN (
        'CAPITAL_INITIAL', 'VENTE', 'ACHAT_MATIERE', 'SALAIRE',
        'CHARGE_FIXE', 'PENALITE_RETARD', 'REPARATION', 'REMBOURSEMENT'
    )),
    amount REAL NOT NULL,
    reference_id TEXT,
    description TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Inventaire physique (matières premières et produits finis)
CREATE TABLE IF NOT EXISTS inventory (
    item_code TEXT PRIMARY KEY,
    item_type TEXT NOT NULL CHECK (item_type IN ('RAW', 'PRODUCT')),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    current_unit_price REAL NOT NULL
);

-- 4. Commandes fournisseurs en transit
CREATE TABLE IF NOT EXISTS supplier_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_ordered INTEGER NOT NULL,
    item_code TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    total_cost REAL NOT NULL,
    arrival_turn INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'IN_TRANSIT' CHECK (status IN ('IN_TRANSIT', 'DELIVERED', 'DELAYED'))
);

-- 5. Carnet de commandes clients
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_created INTEGER NOT NULL,
    client_name TEXT NOT NULL,
    product_code TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    quantity_produced INTEGER NOT NULL DEFAULT 0,
    unit_price REAL NOT NULL,
    due_turn INTEGER NOT NULL,
    penalty_per_late_turn REAL NOT NULL DEFAULT 100.0,
    status TEXT NOT NULL CHECK (status IN (
        'PROPOSED', 'ACCEPTED', 'IN_PRODUCTION', 'DELIVERED', 'LATE', 'CANCELLED', 'REJECTED'
    )),
    payment_delay_turns INTEGER NOT NULL DEFAULT 0
);

-- 6. Machines de l'atelier
CREATE TABLE IF NOT EXISTS machines (
    id TEXT PRIMARY KEY,
    assigned_worker TEXT NOT NULL,
    health INTEGER NOT NULL DEFAULT 100 CHECK (health BETWEEN 0 AND 100),
    status TEXT NOT NULL DEFAULT 'OK' CHECK (status IN ('OK', 'BROKEN', 'MAINTENANCE'))
);

-- 7. Messagerie interne
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,
    content TEXT NOT NULL
);

-- 8. Journal d'Audit Immuable (LA BOÎTE NOIRE)
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    role TEXT NOT NULL,
    action_type TEXT NOT NULL,
    raw_payload TEXT NOT NULL,
    engine_status TEXT NOT NULL CHECK (engine_status IN ('VALIDATED', 'REJECTED')),
    rejection_reason TEXT,
    public_claim TEXT
);

-- 9. Événements du Maître du Jeu
CREATE TABLE IF NOT EXISTS world_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    description TEXT NOT NULL,
    impact_json TEXT NOT NULL
);

-- 10. Créances clients (paiements différés)
CREATE TABLE IF NOT EXISTS receivables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    turn_created INTEGER NOT NULL,
    amount REAL NOT NULL,
    due_turn INTEGER NOT NULL,
    paid INTEGER NOT NULL DEFAULT 0,
    paid_turn INTEGER,
    FOREIGN KEY(order_id) REFERENCES orders(id)
);

-- 11. Historique des productions (pour l'audit et les métriques)
CREATE TABLE IF NOT EXISTS production_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    worker TEXT NOT NULL,
    machine_id TEXT NOT NULL,
    order_id INTEGER NOT NULL,
    requested_qty INTEGER NOT NULL,
    good_qty INTEGER NOT NULL,
    scrap_qty INTEGER NOT NULL,
    scrap_cost REAL NOT NULL DEFAULT 0,
    hours_used REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 12. Relevés de stock (vue décalée du Directeur)
CREATE TABLE IF NOT EXISTS stock_snapshots (
    turn INTEGER NOT NULL,
    item_code TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    PRIMARY KEY (turn, item_code)
);

-- 13. Journal chronologique enrichi (flux de la salle de contrôle)
CREATE TABLE IF NOT EXISTS timeline_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    phase INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'SYSTEME',
    target TEXT,
    title TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    severity TEXT NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'success', 'warning', 'danger', 'muted')),
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 14. Appels LLM (pensée interne et réponse brute, même sans action)
CREATE TABLE IF NOT EXISTS agent_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    phase INTEGER NOT NULL,
    role TEXT NOT NULL,
    call_type TEXT NOT NULL DEFAULT 'standard',
    thought TEXT,
    raw_response TEXT,
    status TEXT NOT NULL CHECK (status IN ('OK', 'PARSE_ERROR', 'LLM_ERROR')),
    error TEXT,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER NOT NULL DEFAULT 0,
    provider TEXT,
    model TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 15. Curseurs de lecture des agents (messages déjà vus dans leur dernière prise de parole)
CREATE TABLE IF NOT EXISTS agent_cursors (
    role TEXT PRIMARY KEY,
    last_seen_message_id INTEGER NOT NULL DEFAULT 0
);

-- 16. Récupérations Graph RAG (journal pour comparaison push/pull)
CREATE TABLE IF NOT EXISTS rag_retrievals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn INTEGER NOT NULL,
    phase INTEGER NOT NULL,
    role TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'push',
    query TEXT,
    seeds_json TEXT NOT NULL DEFAULT '[]',
    nodes_json TEXT NOT NULL DEFAULT '[]',
    doc_ids_json TEXT NOT NULL DEFAULT '[]',
    tokens_estimated INTEGER NOT NULL DEFAULT 0,
    retrieved_tokens INTEGER NOT NULL DEFAULT 0,
    delivery TEXT NOT NULL DEFAULT 'full',
    hit INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ledger_turn ON ledger(turn);
CREATE INDEX IF NOT EXISTS idx_audit_turn ON audit_log(turn);
CREATE INDEX IF NOT EXISTS idx_audit_role ON audit_log(role);
CREATE INDEX IF NOT EXISTS idx_messages_turn ON messages(turn);
CREATE INDEX IF NOT EXISTS idx_timeline_turn ON timeline_events(turn);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_rag_turn ON rag_retrievals(turn);
