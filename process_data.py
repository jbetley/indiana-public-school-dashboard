#########################################
# ICSB Public School Academic Dashboard #
# data cleaning and processing          #
#########################################
# author:   jbetley (https://github.com/jbetley)
# version:  0.9  # noqa: ERA001
# date:     02/21/24

import numpy as np
import pandas as pd

from calculations import (
    # calculate_ahs_average,
    calculate_graduation_rate,
    calculate_proficiency,
    calculate_sat_rate,
    recalculate_total_proficiency,
)
from load_data import (
    # get_adm_data,
    # get_ahs_averages,
    get_corporation_academic_data,
    get_excluded_years,
    # get_graduation_data,
)


def reorder_columns(data: pd.DataFrame, match_cols: list) -> list:
    """
    Takes a list of matching column names and interleaves the columns
    in the dataframe according to the order in the list.

    Args:
        data (pd.DataFrame): academic data
        match_cols (list): list of strings (column names)

    Returns:
        final_cols (list): list of inteleaved columns
    """
    col_list = []

    for i, col in enumerate(match_cols):
        col_list.append([c for c in data.columns if col in c])
        col_list[i].sort()

    final_cols = list(sum(zip(*col_list, strict=False), ())) # testing "strict=False"
    final_cols.insert(0, "Category")

    return final_cols


def check_total_tested(
    df: pd.DataFrame, school_id: str, gradespan: list, typetab: str
) -> pd.DataFrame:
    """
    Drop all columns for a Category if the value of "Total Tested" for
    the Category for the school is null or 0. NOTE: This is essentially
    the same as the check in "Calculate Proficiency"- at some point should combine.

    Args:
    raw_df (pd.DataFrame): academic data
    school_id (str): the SchoolID
    grade_span (list): low and high grades in 2 item list

    Returns:
        data (pd.DataFrame): df with null/0 categories removed
    """
    drop_columns = []

    data = df.copy()

    data["Corporation ID"] = data["Corporation ID"].astype("Int64").astype("str")

    if gradespan[0] >= 9 or (gradespan[1] >=9 and typetab == "hsTab"):
        # (gradespan[0] < 9 and gradespan[1] >=9) and typetab == "hsTab"):
        tested_cols = [
            col
            for col in data.columns.to_list()
            if "Total Tested" in col or "Cohort Count" in col
        ]
    else:
        tested_cols = [
            col
            for col in data.columns.to_list()
            if "Total Tested" in col or "Test N" in col
        ]

    for col in tested_cols:
        if (
            pd.to_numeric(
                data[data["School ID"] == str(school_id)][col], errors="coerce",
            ).sum()
            == 0
            or data[data["School ID"] == str(school_id)][col].isnull().all()
        ):
            if "Total Tested" in col:
                match_string = " Total Tested"
            else:
                match_string = "|Cohort Count" if (
                    gradespan[0] >= 9 or (gradespan[1] >=9 and typetab == "hsTab")
                ) else " Test N"

            matching_cols = data.columns[
                pd.Series(data.columns).str.startswith(col.split(match_string)[0])
            ]

            drop_columns.append(matching_cols.tolist())

    drop_all = [i for sub_list in drop_columns for i in sub_list]

    data = data.drop(drop_all, axis=1).copy()

    return data.reset_index(drop=True)



def clean_academic_data(
    df: pd.DataFrame, school_list: list, gradespan: list, year: str, pagetab: str, typetab: str
) -> pd.DataFrame:
    """
    A big chonky function that takes raw academic data and processes it in
    different ways for multiple pages.

    Args:
        df (pd.DataFrame): raw academic data
        school_list (list): list of school(s)
        grade_span (list): low and high grade in 2 item list
        year (str): selected year

    Returns:
        data (pd.DataFrame): processed dataframe
    """
    raw_data = df.copy()

    school_id = school_list[0]
    
    corp_id = raw_data[raw_data["School ID"] ==
        school_id]["GEO Corp"].unique()[0].astype(str)

    is_analysis = False

    # school_list will either have one element (infoTab) or be a
    # list (analysisTab)
    if len(school_list) > 1:
        is_analysis = True

    # on academic analysis page- need comp and corp data
    if is_analysis is True:

        corp_data = get_corporation_academic_data(corp_id, gradespan)

        # add columns not in corp database
        corp_data["School ID"] = corp_data["Corporation ID"]
        corp_data["School Name"] = corp_data["Corporation Name"]

        with pd.option_context("future.no_silent_downcasting", True):
            corp_data = corp_data.fillna(value=np.nan)

        # merge - result includes school, school corp, and comparable schools if
        # multiple school ids in the schools variable
        school_data = pd.concat([raw_data, corp_data], axis=0)

    else:
        school_data = raw_data.copy()

    # Drop years of data that have been excluded by the
    # selected year (are later than)
    excluded_years = get_excluded_years(year, "academic")

    if excluded_years:
        school_data = school_data[~school_data["Year"].isin(excluded_years)]

    if len(school_data.index) < 1 or school_data.empty:
        return pd.DataFrame()

    school_data = school_data.sort_values(by="Year", ascending=False)

    school_data = school_data.reset_index(drop=True)

    # drop "ELA/EBRW and Math" columns
    if gradespan[0] >= 9 or (
        (gradespan[0] < 9 and gradespan[1] >=9) and typetab == "hsTab"
    ):
        school_data = school_data.drop(
            list(school_data.filter(regex="EBRW and Math")), axis=1,
        )
    else:
        school_data = school_data.drop(
            list(school_data.filter(regex="ELA and Math")), axis=1,
        )

    data = check_total_tested(school_data, school_id, gradespan, typetab)

    # HS data
    if gradespan[0] >= 9 or (
        (gradespan[0] < 9 and gradespan[1] >=9) and typetab == "hsTab"
    ):
        processed_data = data.copy()

        # In Cohort Grad Rate
        if "Total|Cohort Count" in processed_data.columns:
            processed_data = calculate_graduation_rate(processed_data)

        # SAT Benchmark proficiency
        if "Total|EBRW Total Tested" in processed_data.columns:
            processed_data = calculate_sat_rate(processed_data)

    # K8 data
    else:
        processed_data = data.copy()

        processed_data = calculate_proficiency(processed_data)

        # In order for an apples to apples comparison between School Total Proficiency,
        # we need to recalculate it for the comparison schools using the same grade span
        # as the selected school. E.g., school is k-5, comparison school is k-8, we
        # recalculate comparison school totals using only grade k-5 data.
        comparison_data = processed_data.loc[
            processed_data["School ID"] != school_id
        ].copy()

        school_data = processed_data.loc[
            processed_data["School ID"] == school_id
        ].copy()

        revised_totals = recalculate_total_proficiency(comparison_data, school_data)

        processed_data = processed_data.set_index(["School ID", "Year"])
        processed_data.update(revised_totals.set_index(["School ID", "Year"]))

        # this is school, school corporation, and comparable school data
        processed_data = processed_data.reset_index()

        # print("processed_data")
        # filename99 = "processed_data.csv"
        # processed_data.to_csv(filename99, index=False)
        
    # the dataframe can be empty if all columns other than the 1st
    # Year are null or if the dataframe has no school_id
    if (
        processed_data.iloc[:, 1:].isna().all().all()
        or str(school_id) not in processed_data["School ID"].values
    ):
        return pd.DataFrame()

    else:  # noqa: RET505
        ## Keep five years of data at most
        years = processed_data["Year"].unique().tolist()

        if len(years) > 5:
            keep_years = years[:5]
            processed_data = processed_data[processed_data["Year"].isin(keep_years)]

        # TODO add multipage analysis data processing here
        # TODO: (currently in get_multiyear_data)

        # analysis page (single)
        if is_analysis is True:
            ## HS/AHS academic_analysis_single
            # if school_type == "HS" or school_type == "AHS":
            if gradespan[0] >= 9 or (gradespan[1] >=9 and typetab == "hsTab"):
                # (gradespan[0] < 9 and gradespan[1] >=9) and typetab == "hsTab" ):
                hs_data = processed_data.copy()

                # NOTE: Cohort data (not currently kept): Actual Graduates,
                # Actual Enrollment, CCR
                # analysis_data = hs_data.filter(  # noqa: ERA001, RUF100
                # regex=r"School ID|School Name|Low Grade|High Grade
                # |Corporation ID|Corporation Name|Graduation Rate$
                # |Total Student Count|Graduates|Benchmark \%|^Year$",
                # axis=1,  # noqa: ERA001
                # ).copy()

                analysis_data = hs_data.drop(
                    list(hs_data.filter(regex="EBRW and Math")), axis=1,
                )

                # get index of rows where school_id matches selected school
                # (TODO: Just the first row?)
                school_idx = analysis_data.index[
                    analysis_data["School ID"] == str(school_id)
                ].tolist()[0]

                # drop all columns where the row at school_name_idx has a NaN value
                analysis_data = analysis_data.loc[:, ~hs_data.iloc[school_idx].isna()]

                # want all IDs to be strings throughout the process
                analysis_data["School ID"] = analysis_data["School ID"].astype(str)
                analysis_data["Corporation ID"] = analysis_data["Corporation ID"].astype(str)

                return analysis_data

            ## K8 academic_analysis_single
            else:  # noqa: RET505

                analysis_data = processed_data.copy()
                # NOTE: Testing unfiltered data
                # analysis_data = k8_data.filter(  # noqa: ERA001, RUF100
                #     regex=r"\|ELA Proficient %$|\|Math Proficient %$|IREAD Proficient %|^Year$|Low|High|School Name|School ID|Corporation ID",  # noqa: E501, ERA001
                #     axis=1,  # noqa: ERA001
                # )  # noqa: ERA001, RUF100

                analysis_data = analysis_data.sort_values("Year").reset_index(drop=True)

                analysis_data = analysis_data[
                    analysis_data.columns[
                        ~analysis_data.columns.str.contains(r"Female|Male")
                    ]
                ]

                # We don't want to get rid of "***" yet, but we also don't
                # want to pass through a dataframe that that is all "***" - so
                # we convert create a copy, coerce all of the academic columns
                # to numeric and check to see if the entire dataframe for NaN
                check_for_unchartable_data = analysis_data.copy()

                check_for_unchartable_data.drop(
                    ["School Name", "School ID", "Low Grade", "High Grade", "Year"],
                    axis=1,
                    inplace=True,
                )

                for col in check_for_unchartable_data.columns:
                    check_for_unchartable_data[col] = pd.to_numeric(
                        check_for_unchartable_data[col], errors="coerce",
                    )

                # one last check
                if (
                    (gradespan[1] < 9 or (gradespan[0] < 9 and typetab == "k8Tab")) 
                        # ((gradespan[0] < 9 and gradespan[1] >=9) and typetab == "k8Tab")
                    and (len(analysis_data.index) > 0)
                ) and check_for_unchartable_data.isnull().all().all() is True:

                # if (
                #     (school_type == "K8" or school_type == "K12")
                #     and len(analysis_data.index) > 0
                # ) and check_for_unchartable_data.isnull().all().all() is True:
                    # and check_for_unchartable_data.isnull().all().all() == True:

                    return pd.DataFrame()

                else:  # noqa: RET505

                    # want all IDs to be strings throughout the process
                    analysis_data["School ID"] = analysis_data["School ID"].astype(str)
                    analysis_data["Corporation ID"] = \
                        analysis_data["Corporation ID"].astype(str)

                    return analysis_data

        # TODO: ORIGINAL AND NEW ARE IDENTICAL (EXCEPT M/F) for single school
        # TODO: TEST SAME FOR ANALYSIS ????
        else:

            final_school_data = processed_data[
                processed_data["School ID"] == str(school_id)
            ].copy()

            # want all IDs to be strings throughout the process
            final_school_data["School ID"] = final_school_data["School ID"].astype(str)
            final_school_data["Corporation ID"] = \
                final_school_data["Corporation ID"].astype(str)

            return final_school_data



# def clean_adm_data(df: pd.DataFrame) -> pd.DataFrame:
#     """
#     Takes raw dataframe of adm data and produce display ready dataframe

#     Args:
#         df (pd.DataFrame): raw adm data

#     Returns:
#         final (pd.DataFrame): processed ADM dataframe
#     """
#     data = df.copy()

#     # drop "Virtual ADM"
#     data = data.drop(
#         list(
#             data.filter(
#                 regex="Fall Virtual ADM|Spring Virtual ADM|School ID|Corporation ID|Corporation Name|School Name",  # noqa: E501
#             ),
#         ),
#         axis=1,
#     )

#     # Each adm average requires 2 columns (Fall and Spring). If there are an
#     # odd number of columns after the above drop, that means that the last
#     # column is a Fall without a Spring, so we store that column, drop it,
#     # and add it back later
#     last_col = pd.DataFrame()

#     if (len(data.columns) % 2) != 0:
#         last_col_name = str(int(data.columns[-1][:4]) + 1)
#         last_col[last_col_name] = data[data.columns[-1]]
#         data = data.drop(data.columns[-1], axis=1)

#     # get years with data
#     adm_columns = [c[:4] for c in data.columns if "Spring" in c]

#     # make numbers
#     for col in data:
#         data[col] = pd.to_numeric(data[col], errors="coerce")

#     # Average each group of 2 columns and use name of 2nd column
#     # (Spring) for result
#     final = data.groupby(np.arange(len(data.columns)) // 2, axis=1).mean()
#     final.columns = adm_columns

#     if not last_col.empty:
#         final[last_col_name] = last_col[last_col_name]

#     return final