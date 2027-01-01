
import streamlit as st
from core import database

st.set_page_config(
    page_title="My Subjects | LIFEQUEST AI",
    page_icon="📖",
    layout="wide"
)

st.title("📖 My Subjects")
st.caption("Organise your subjects and track chapter completion.")

st.divider()

# Add subject
st.subheader("➕ Add New Subject")

with st.form("add_subject_form"):
    name = st.text_input(
        "Subject Name",
        placeholder="Example: Financial Accounting"
    )

    description = st.text_area(
        "Description",
        placeholder="Optional subject details"
    )

    submitted = st.form_submit_button(
        "Add Subject",
        use_container_width=True
    )

    if submitted:
        if not name.strip():
            st.error("Please enter a subject name.")
        else:
            try:
                database.add_subject(name, description)
                st.success("Subject added successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Could not add subject: {e}")

st.divider()

# Subject list
st.subheader("📚 Your Subjects")

subjects = database.get_subjects()

if not subjects:
    st.info("No subjects added yet. Add your first subject above.")

else:
    for subject in subjects:

        chapters = database.get_chapters(subject["id"])
        completed = sum(
            1 for chapter in chapters
            if chapter["completed"]
        )

        total = len(chapters)

        with st.container(border=True):

            st.markdown(f"### {subject['name']}")

            if subject["description"]:
                st.caption(subject["description"])

            st.write(f"Chapters: {total}")
            st.write(f"Completed: {completed}")

            if total:
                st.progress(completed / total)

            # Add chapter
            with st.expander("➕ Add Chapter"):
                with st.form(f"chapter_form_{subject['id']}"):

                    chapter_name = st.text_input(
                        "Chapter Name",
                        key=f"chapter_name_{subject['id']}"
                    )

                    add_chapter = st.form_submit_button("Add Chapter")

                    if add_chapter:
                        if chapter_name.strip():
                            database.add_chapter(
                                subject["id"],
                                chapter_name
                            )
                            st.success("Chapter added!")
                            st.rerun()
                        else:
                            st.error("Enter a chapter name.")

            # Chapter list
            if chapters:
                st.markdown("**Chapters**")

                for chapter in chapters:
                    is_completed = bool(chapter["completed"])

                    new_status = st.checkbox(
                        chapter["name"],
                        value=is_completed,
                        key=f"chapter_{chapter['id']}"
                    )

                    if new_status != is_completed:
                        database.set_chapter_completed(
                            chapter["id"],
                            new_status
                        )
                        st.rerun()

            # Edit subject
            with st.expander("✏️ Edit Subject"):
                with st.form(f"edit_subject_{subject['id']}"):

                    new_name = st.text_input(
                        "Subject Name",
                        value=subject["name"]
                    )

                    new_description = st.text_area(
                        "Description",
                        value=subject["description"]
                    )

                    save = st.form_submit_button("Save Changes")

                    if save:
                        try:
                            database.update_subject(
                                subject["id"],
                                new_name,
                                new_description
                            )
                            st.success("Subject updated!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

            # Delete subject
            with st.expander("⚠️ Delete Subject"):
                st.warning(
                    "Deleting a subject also deletes its chapters."
                )

                confirm = st.checkbox(
                    "I understand",
                    key=f"confirm_{subject['id']}"
                )

                if st.button(
                    "Delete Subject",
                    key=f"delete_subject_{subject['id']}",
                    disabled=not confirm
                ):
                    database.delete_subject(subject["id"])
                    st.rerun()

st.divider()

st.caption("LIFEQUEST AI • Every chapter completed is progress.")

