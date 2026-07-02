from app import db
from datetime import datetime

class Deployment(db.Model):
    __tablename__ = 'deployments'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    team = db.Column(db.String(100), default='Unassigned')
    git_commit = db.Column(db.String(40), default='')
    status = db.Column(db.String(20), default='pending')  # pending, in_progress, completed, rolled_back
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    steps = db.relationship('Step', backref='deployment', lazy='dynamic', cascade='all, delete-orphan', order_by='Step.order')
    snapshots = db.relationship('Snapshot', backref='deployment', lazy='dynamic', cascade='all, delete-orphan', order_by='Snapshot.created_at')

    def __repr__(self):
        return f'<Deployment {self.title}>'

class Step(db.Model):
    __tablename__ = 'steps'
    id = db.Column(db.Integer, primary_key=True)
    deployment_id = db.Column(db.Integer, db.ForeignKey('deployments.id'), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    owner = db.Column(db.String(100), default='Unassigned')
    order = db.Column(db.Integer, default=0)
    is_complete = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Step {self.description[:30]}>'

class Snapshot(db.Model):
    __tablename__ = 'snapshots'
    id = db.Column(db.Integer, primary_key=True)
    deployment_id = db.Column(db.Integer, db.ForeignKey('deployments.id'), nullable=False)
    snapshot_data = db.Column(db.Text, nullable=False)  # JSON string of steps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Snapshot {self.id} for deployment {self.deployment_id}>'
