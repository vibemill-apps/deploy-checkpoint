import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///deployments.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

from models import Deployment, Step, Snapshot

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}

@app.route('/')
def index():
    deployments = Deployment.query.order_by(Deployment.created_at.desc()).all()
    return render_template('index.html', deployments=deployments)

@app.route('/deployments', methods=['POST'])
def create_deployment():
    title = request.form.get('title', '').strip()
    team = request.form.get('team', '').strip()
    git_commit = request.form.get('git_commit', '').strip()

    if not title:
        flash('Deployment title is required.', 'danger')
        return redirect(url_for('index'))

    deployment = Deployment(
        title=title,
        team=team or 'Unassigned',
        git_commit=git_commit,
        status='pending'
    )
    db.session.add(deployment)
    db.session.commit()
    flash('Deployment created.', 'success')
    return redirect(url_for('index'))

@app.route('/deployments/<int:id>/delete', methods=['POST'])
def delete_deployment(id):
    deployment = Deployment.query.get_or_404(id)
    db.session.delete(deployment)
    db.session.commit()
    flash('Deployment deleted.', 'success')
    return redirect(url_for('index'))

@app.route('/deployments/<int:deployment_id>/steps', methods=['POST'])
def add_step(deployment_id):
    deployment = Deployment.query.get_or_404(deployment_id)
    description = request.form.get('description', '').strip()
    owner = request.form.get('owner', '').strip()

    if not description:
        flash('Step description is required.', 'danger')
        return redirect(url_for('index'))

    order = len(deployment.steps) + 1
    step = Step(
        deployment_id=deployment.id,
        description=description,
        owner=owner or 'Unassigned',
        order=order,
        is_complete=False
    )
    db.session.add(step)
    db.session.commit()
    flash('Step added.', 'success')
    return redirect(url_for('index'))

@app.route('/steps/<int:id>/toggle', methods=['POST'])
def toggle_step(id):
    step = Step.query.get_or_404(id)
    step.is_complete = not step.is_complete
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/steps/<int:id>/delete', methods=['POST'])
def delete_step(id):
    step = Step.query.get_or_404(id)
    db.session.delete(step)
    db.session.commit()
    flash('Step deleted.', 'success')
    return redirect(url_for('index'))

@app.route('/deployments/<int:deployment_id>/snapshot', methods=['POST'])
def create_snapshot(deployment_id):
    deployment = Deployment.query.get_or_404(deployment_id)
    # Capture current step states as JSON
    steps_data = []
    for step in deployment.steps:
        steps_data.append({
            'id': step.id,
            'description': step.description,
            'owner': step.owner,
            'order': step.order,
            'is_complete': step.is_complete
        })
    snapshot = Snapshot(
        deployment_id=deployment.id,
        snapshot_data=json.dumps(steps_data),
        created_at=datetime.utcnow()
    )
    db.session.add(snapshot)
    db.session.commit()
    flash('Snapshot created at step ' + str(len(deployment.steps)) + '.', 'success')
    return redirect(url_for('index'))

@app.route('/deployments/<int:deployment_id>/rollback/<int:snapshot_id>', methods=['POST'])
def rollback_to_snapshot(deployment_id, snapshot_id):
    deployment = Deployment.query.get_or_404(deployment_id)
    snapshot = Snapshot.query.get_or_404(snapshot_id)

    if snapshot.deployment_id != deployment.id:
        flash('Snapshot does not belong to this deployment.', 'danger')
        return redirect(url_for('index'))

    # Restore steps from snapshot
    steps_data = json.loads(snapshot.snapshot_data)
    # Delete existing steps
    Step.query.filter_by(deployment_id=deployment.id).delete()
    # Re-create steps from snapshot
    for step_dict in steps_data:
        new_step = Step(
            deployment_id=deployment.id,
            description=step_dict['description'],
            owner=step_dict['owner'],
            order=step_dict['order'],
            is_complete=step_dict['is_complete']
        )
        db.session.add(new_step)
    db.session.commit()
    flash(f'Rolled back to snapshot from {snapshot.created_at.strftime("%Y-%m-%d %H:%M")} UTC.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
# tweak
