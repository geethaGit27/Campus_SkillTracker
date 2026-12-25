    result = batch_results.get(student_id, {})

    report_data.append({
        "Register Number": student["register_number"],
        "Student Name": student["student_name"],
        "Student ID": student_id,
        "Status": result.get("status", "Pending"),
        "Marks": result.get("total_marks"),
        "Remarks": result.get("remarks") or ""
    })

report_df = pd.DataFrame(report_data)

st.dataframe(
    report_df,
    use_container_width=True,
    hide_index=True
)

# =========================================================
# DOWNLOAD REPORT
# =========================================================

excel_buffer = BytesIO()

with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    report_df.to_excel(
        writer,
        index=False,
        sheet_name="Marks Report"
    )

    summary_df.to_excel(
        writer,
        index=False,
        sheet_name="Submission Summary"
    )

excel_buffer.seek(0)

st.download_button(
    label="📥 Download Marks Report",
    data=excel_buffer.getvalue(),
    file_name=f"Marks_Report_{selected_batch}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True
)

# =========================================================
# FOOTER
# =========================================================

st.divider()
st.caption("Campus SkillTrack | Assessment & Marks Administration")
