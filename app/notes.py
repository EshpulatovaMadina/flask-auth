from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from app import db
from app.forms import NoteForm
from app.models import Note

notes_bp = Blueprint("notes", __name__)


@notes_bp.route("/", methods=["GET", "POST"])
@login_required
def list_notes():
    form = NoteForm()
    if form.validate_on_submit():
        note = Note(body=form.body.data, author=current_user)
        db.session.add(note)
        db.session.commit()
        flash("Note saved.", "success")
        return redirect(url_for("notes.list_notes"))

    notes = (
        current_user.notes.order_by(Note.created_at.desc()).all()
    )
    return render_template("notes/list.html", form=form, notes=notes)


@notes_bp.route("/<int:note_id>/delete", methods=["POST"])
@login_required
def delete_note(note_id):
    note = Note.query.get_or_404(note_id)
    if note.user_id != current_user.id:
        abort(403)
    db.session.delete(note)
    db.session.commit()
    flash("Note deleted.", "info")
    return redirect(url_for("notes.list_notes"))
