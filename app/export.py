from flask import Blueprint, make_response, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import date, timedelta
from .models import ClockRecord, Task, LeaveRequest
import csv
import io

export = Blueprint('export', __name__)


@export.route('/export/timesheet/csv')
@login_required
def export_csv():
    today      = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end   = week_start + timedelta(days=6)

    records = ClockRecord.query.filter(
        ClockRecord.user_id == current_user.id,
        ClockRecord.date >= week_start,
        ClockRecord.date <= week_end
    ).order_by(ClockRecord.date).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(['TimePulse — Weekly Timesheet'])
    writer.writerow(['Employee', current_user.full_name])
    writer.writerow(['Department', current_user.department])
    writer.writerow(['Period', f'{week_start} to {week_end}'])
    writer.writerow(['Generated', date.today().strftime('%d %B %Y')])
    writer.writerow([])
    writer.writerow(['Date', 'Clock In', 'Clock Out', 'Hours Worked', 'Notes'])

    total_hours = 0.0
    for r in records:
        clock_in  = r.clock_in.strftime('%H:%M')  if r.clock_in  else '-'
        clock_out = r.clock_out.strftime('%H:%M') if r.clock_out else '-'
        writer.writerow([
            r.date.strftime('%A, %d %b %Y'),
            clock_in,
            clock_out,
            r.hours_worked,
            r.notes
        ])
        total_hours += r.hours_worked

    writer.writerow([])
    writer.writerow(['', '', 'Total Hours', round(total_hours, 2)])

    # Add tasks section
    writer.writerow([])
    writer.writerow(['Tasks This Week'])
    writer.writerow(['Date', 'Task', 'Project', 'Hours'])

    tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.date >= week_start,
        Task.date <= week_end
    ).order_by(Task.date).all()

    for t in tasks:
        writer.writerow([
            t.date.strftime('%A, %d %b %Y'),
            t.name,
            t.project,
            t.hours
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = (
        f'attachment; filename=timesheet_{week_start}_{current_user.full_name.replace(" ","_")}.csv'
    )
    response.headers['Content-Type'] = 'text/csv'
    return response


@export.route('/export/timesheet/pdf')
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    today      = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end   = week_start + timedelta(days=6)

    records = ClockRecord.query.filter(
        ClockRecord.user_id == current_user.id,
        ClockRecord.date >= week_start,
        ClockRecord.date <= week_end
    ).order_by(ClockRecord.date).all()

    buffer = io.BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=A4,
                               rightMargin=2*cm, leftMargin=2*cm,
                               topMargin=2*cm, bottomMargin=2*cm)

    styles   = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle('title', parent=styles['Heading1'],
                                 fontSize=18, textColor=colors.HexColor('#1D9E75'))
    elements.append(Paragraph('TimePulse — Weekly Timesheet', title_style))
    elements.append(Spacer(1, 0.3*cm))

    # Employee info
    info_style = ParagraphStyle('info', parent=styles['Normal'], fontSize=10)
    elements.append(Paragraph(f'<b>Employee:</b> {current_user.full_name}', info_style))
    elements.append(Paragraph(f'<b>Department:</b> {current_user.department}', info_style))
    elements.append(Paragraph(f'<b>Period:</b> {week_start.strftime("%d %b %Y")} to {week_end.strftime("%d %b %Y")}', info_style))
    elements.append(Paragraph(f'<b>Generated:</b> {today.strftime("%d %B %Y")}', info_style))
    elements.append(Spacer(1, 0.5*cm))

    # Timesheet table
    table_data = [['Date', 'Clock In', 'Clock Out', 'Hours', 'Notes']]
    total_hours = 0.0

    for r in records:
        clock_in  = r.clock_in.strftime('%H:%M')  if r.clock_in  else '-'
        clock_out = r.clock_out.strftime('%H:%M') if r.clock_out else '-'
        table_data.append([
            r.date.strftime('%a, %d %b %Y'),
            clock_in,
            clock_out,
            str(r.hours_worked),
            r.notes or '-'
        ])
        total_hours += r.hours_worked

    table_data.append(['', '', 'Total', str(round(total_hours, 2)), ''])

    table = Table(table_data, colWidths=[4.5*cm, 2.5*cm, 2.5*cm, 2*cm, 5*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (-1, 0),  colors.HexColor('#1D9E75')),
        ('TEXTCOLOR',   (0, 0), (-1, 0),  colors.white),
        ('FONTNAME',    (0, 0), (-1, 0),  'Helvetica-Bold'),
        ('FONTSIZE',    (0, 0), (-1, 0),  10),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#F5F5F5')]),
        ('BACKGROUND',  (0, -1), (-1, -1), colors.HexColor('#E1F5EE')),
        ('FONTNAME',    (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID',        (0, 0), (-1, -1),  0.5, colors.HexColor('#CCCCCC')),
        ('ALIGN',       (1, 0), (3, -1),   'CENTER'),
        ('FONTSIZE',    (0, 1), (-1, -1),  9),
        ('PADDING',     (0, 0), (-1, -1),  6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 0.8*cm))

    # Tasks table
    tasks = Task.query.filter(
        Task.user_id == current_user.id,
        Task.date >= week_start,
        Task.date <= week_end
    ).order_by(Task.date).all()

    if tasks:
        elements.append(Paragraph('Tasks This Week', styles['Heading2']))
        elements.append(Spacer(1, 0.3 * cm))
        task_data = [['Date', 'Task', 'Project', 'Hours']]
        for t in tasks:
            task_data.append([
                t.date.strftime('%a, %d %b %Y'),
                Paragraph(t.name, ParagraphStyle('task', parent=styles['Normal'], fontSize=9)),
                t.project,
                str(t.hours)
            ])
        task_table = Table(task_data, colWidths=[4 * cm, 9 * cm, 3.5 * cm, 2 * cm])
        task_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1D9E75')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        elements.append(task_table)

    doc.build(elements)
    buffer.seek(0)

    response = make_response(buffer.read())
    response.headers['Content-Disposition'] = (
        f'attachment; filename=timesheet_{week_start}_{current_user.full_name.replace(" ","_")}.pdf'
    )
    response.headers['Content-Type'] = 'application/pdf'
    return response