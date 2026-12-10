import pandas as pd

# Load Job Roles Dataset
df = pd.read_excel("Job_Roles_Dataset.xlsx")
df = df.fillna('')

print("Total Job Roles:", len(df))
print(df.head())
print("\nColumn Names:")
print(df.columns.tolist())


def match_job_roles(found_skills):

    results = []

    resume_skills = [skill.lower().strip() for skill in found_skills]

    for _, row in df.iterrows():

        core_skills = [
            skill.strip()
            for skill in str(row['Core Skills']).split(';')
            if skill.strip()
        ]

        additional_skills = [
            skill.strip()
            for skill in str(row['Additional / Preferred Skills']).split(';')
            if skill.strip()
        ]

        soft_skills = [
            skill.strip()
            for skill in str(row['Soft Skills']).split(';')
            if skill.strip()
        ]

        matched_core = [
            skill for skill in core_skills
            if skill.lower() in resume_skills
        ]

        matched_additional = [
            skill for skill in additional_skills
            if skill.lower() in resume_skills
        ]

        matched_soft = [
            skill for skill in soft_skills
            if skill.lower() in resume_skills
        ]

        core_score = (
            len(matched_core) / len(core_skills) * 60
            if core_skills else 0
        )

        additional_score = (
            len(matched_additional) / len(additional_skills) * 25
            if additional_skills else 0
        )

        soft_score = (
            len(matched_soft) / len(soft_skills) * 15
            if soft_skills else 0
        )

        total_score = core_score + additional_score + soft_score

        results.append({
            'Job Role': row['Job Role'],
            'Job Category': row['Job Category'],
            'Experience': row['Typical Experience'],
            'Role Summary': row['Role Summary'],
            'Match Percentage': round(total_score, 2),

            'Matched Core Skills': matched_core,
            'Missing Core Skills': [
                skill for skill in core_skills
                if skill not in matched_core
            ],

            'Matched Additional Skills': matched_additional,
            'Missing Additional Skills': [
                skill for skill in additional_skills
                if skill not in matched_additional
            ],

            'Matched Soft Skills': matched_soft,
            'Missing Soft Skills': [
                skill for skill in soft_skills
                if skill not in matched_soft
            ]
        })

    # Sort results by match percentage
    results.sort(
        key=lambda x: x['Match Percentage'],
        reverse=True
    )

    # Remove low-scoring recommendations
    filtered_results = [
        job for job in results
        if job['Match Percentage'] >= 50
    ]

    return filtered_results if filtered_results else results[:5]


if __name__ == "__main__":

    test_skills = [
        "Python",
        "SQL",
        "Excel",
        "Power BI",
        "Pandas",
        "NumPy",
        "Data Analysis"
    ]

    matches = match_job_roles(test_skills)

    for job in matches[:5]:
        print("\nJob Role:", job['Job Role'])
        print("Match:", job['Match Percentage'], "%")
        print("Matched Core Skills:", job['Matched Core Skills'])
        print("Missing Core Skills:", job['Missing Core Skills'])
        print("Matched Soft Skills:", job['Matched Soft Skills'])
