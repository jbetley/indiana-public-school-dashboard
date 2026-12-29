#########################################
# ICSB Public School Academic Dashboard #
# calculation functions                 #
#########################################
# author:   jbetley (https://github.com/jbetley)
# version:  0.998  # noqa: ERA001
# date:     12/28/26

from typing import Tuple  # noqa: UP035

import numpy as np
import numpy.typing as npt
import pandas as pd
import scipy.spatial as spatial


def conditional_fillna(data: pd.DataFrame) -> pd.DataFrame:
    """
    conditional fillna based on column name using substrings to identify columns

    Args:
        data (pd.DataFrame): academic data dataframe

    Returns:
        pd.DataFrame: the same dataframe with the nans filled
    """
    data.columns = data.columns.astype(str)

    fill_with_na = [i for i in data.columns if "Rate" in i or "Rating" in i]
    data[fill_with_na] = data[fill_with_na].fillna(value="")

    fill_with_dash = [
        i
        for i in data.columns
        if "Diff" in i or "Tested" in i or "N-Size" in i or "(N)" in i
    ]

    # \u2014 is an em dash (—)
    data[fill_with_dash] = data[fill_with_dash].fillna(value="\u2014")

    fill_with_no_data = [
        i
        for i in data.columns
        if "Rate" not in i or "Diff" not in i or "Tested" not in i
    ]
    data[fill_with_no_data] = data[fill_with_no_data].fillna(value="No Data")

    return data


def calculate_percentage(numerator: str, denominator: str) -> npt.NDArray:
    """
    Calculates a percentage given a numerator and a denominator, while accounting for
    two special cases: a string representing insufficent n-size ("***") and certain
    conditions where a "0" value has a different result. The function does the
    following:
      1) When either the numerator or the denominator is equal to "***", the function
        returns "****"
      2) When either the numerator or the denominator is null/nan, the function
        returns "None"
      3) When the numerator is null/nan, but the denominator is not, the function
        returns "0"
      4) if none of the above are true, the function divides the numerator by the
        denominator.
    Args:
        numerator (str): numerator (is a str to account for special cases)
        denominator (str): denominator (is a str to account for special cases)

    Returns:
        float|None|str: see conditions
    """
    return np.where(
        (numerator == "***") | (denominator == "***"),
        "***",
        np.where(  # type: ignore
            pd.to_numeric(numerator, errors="coerce").isna()
            & pd.to_numeric(denominator, errors="coerce").isna(),
            None,
            np.where(
                pd.to_numeric(numerator, errors="coerce").isna(),
                0,
                pd.to_numeric(numerator, errors="coerce")
                / pd.to_numeric(denominator, errors="coerce"),
            ),
        ),
    )


def calculate_difference(value1: str, value2: str) -> npt.NDArray:
    """
    Calculate the difference between two dataframes with specific mixed datatypes
    and conditions.

    Args:
        value1 (str): first value (is a str to account for special cases)
        value2 (str): second value (is a str to account for special cases)

    Returns:
        float|None|str: see conditions
    """

    return np.where(
        (value1 == "***") | (value2 == "***"),
        "***",
        np.where(  # type: ignore
            pd.to_numeric(value1, errors="coerce").isna(),
            None,
            pd.to_numeric(value1, errors="coerce")
            - pd.to_numeric(value2, errors="coerce"),
        ),
    )


def calculate_graduation_rate(data: pd.DataFrame) -> pd.DataFrame:
    """
    Wrapper around calculate_percentage() used to calculate graduation rate from a
    dataframe (Graduates / Cohort Count)

    Args:
        data (pd.DataFrame): dataframe of graduation data

    Returns:
        pd.DataFrame: the same dataframe with "Graduation Rate" column added.
    """
    cohorts = data[
        data.columns[data.columns.str.contains(r"Cohort Count")]
    ].columns.tolist()

    for cohort in cohorts:
        if cohort in data.columns:
            cat_sub = cohort.split("|Cohort Count")[0]
            data[cat_sub + "|Graduation Rate"] = calculate_percentage(
                data[cat_sub + "|Graduates"], data[cohort],
            )

    return data


def calculate_sat_rate(data: pd.DataFrame) -> pd.DataFrame:
    """
    Wrapper around calculate_percentage() used to calculate SAT At Benchmark %
    dataframe (At Benchmark / Total Tested)

    Args:
        data (pd.DataFrame): dataframe of SAT data

    Returns:
        pd.DataFrame: the same dataframe with "Benchmark %" column added.
    """
    tested = data[
        data.columns[data.columns.str.contains(r"Total Tested")]
    ].columns.tolist()

    for test in tested:
        if test in data.columns:
            # get Category + Subject string
            cat_sub = test.split(" Total Tested")[0]
            data[cat_sub + " Benchmark %"] = calculate_percentage(
                data[cat_sub + " At Benchmark"], data[test],
            )

    return data


def calculate_proficiency(df: pd.DataFrame) -> pd.DataFrame:
    """
    Wrapper around calculate_percentage() used to calculate ILEARN Proficiency
    from academic dataframe (Total Proficient / Total Tested) and IREAD Proficiency
    from (IREAD Pass N / IREAD Test N ). If Tested == 0 or NaN or if Tested > 0,
    but Proficient is NaN, all associated columns are dropped.

    Args:
        data (pd.DataFrame): dataframe of ILEARN data

    Returns:
        pd.DataFrame: the same dataframe with "Proficient %" column added.
    """
    data = df.copy()

    # Get a list of all "Total Tested" columns except those for ELA & Math
    tested_categories = data[
        data.columns[data.columns.str.contains(r"Total Tested|IREAD Test N")]
    ].columns.tolist()

    tested_categories = [i for i in tested_categories if "ELA and Math" not in i]

    for tested in tested_categories:
        if tested in data.columns:
            if "Total Tested" in tested:
                cat_sub = tested.split(" Total Tested")[0]
                total_proficient = cat_sub + " Total Proficient"
                proficiency = cat_sub + " Proficient %"
            elif "IREAD Test" in tested:
                cat_sub = tested.split("|IREAD Test N")[0]
                total_proficient = cat_sub + "|IREAD Pass N"
                proficiency = cat_sub + "|IREAD Proficient %"

            # drop the entire category if ("Tested" == 0 or NaN) or if
            # ("Tested" > 0 and "Total Proficient" is NaN. A "Total Proficient"
            # value of NaN means it was a "***" before being converted to numeric
            # we use sum/all because there could be one or many columns
            if (
                pd.to_numeric(data[tested], errors="coerce").sum() == 0
                or pd.isna(data[tested]).all()
            ) | (
                pd.to_numeric(data[tested], errors="coerce").sum() > 0
                and pd.isna(data[total_proficient]).all()
            ):
                data = data.drop([tested, total_proficient], axis=1)
            else:
                data[proficiency] = calculate_percentage(
                    data[total_proficient], data[tested],
                )

    return data


def recalculate_total_proficiency(
    data: pd.DataFrame, school_data: pd.DataFrame,
) -> pd.DataFrame:
    """
    In order for an apples to apples comparison between aggregated school corporation
    academic data and the academic data of the selected school, we need to recalculate
    Total School Proficiency for the school corporation in which the school is located
    for both Math and ELA using only the grade levels for which we have school data.

    Args:
        corp_data (pd.DataFrame):   academic data for the school corporation in which
                                    the school is located and/or comparable schools
        school_data (pd.DataFrame): school academic data

    Returns:
        pd.DataFrame: the dataframe after Total Proficiency is recalculated
    """

    revised_data = data.copy()
    revised_totals = pd.DataFrame()

    # TODO: I put this in here temporarily for some reason - I think the commented
    # TODO: out line is the correct one, but need to test to be sure.
    if "School Name" not in revised_data:  # remove
        revised_data["School Name"] = "TEMP"  # remove
    # revised_totals["School ID"] = revised_data["School ID"]  # noqa: ERA001
    revised_totals[["Year", "School ID", "School Name"]] = revised_data[
        ["Year", "School ID", "School Name"]
    ]  # remove

    numeric_columns = [
        c
        for c in revised_data.columns
        if c not in ["School Name", "School ID", "Low Grade", "High Grade"]
    ]

    for col in numeric_columns:
        revised_data[col] = pd.to_numeric(revised_data[col], errors="coerce")

    # get a list of the school grades offered by the school
    all_cols = school_data.columns.to_list()
    school_grades = [g.split("|")[0] for g in all_cols if g.startswith("Grade")]
    school_grades = list(set(school_grades))

    math_prof = [e + "|Math Total Proficient" for e in school_grades]
    math_test = [e + "|Math Total Tested" for e in school_grades]
    ela_prof = [e + "|ELA Total Proficient" for e in school_grades]
    ela_test = [e + "|ELA Total Tested" for e in school_grades]

    # filter school corp data by available grades, and recalculate Total
    # Proficiency for both Math and ELA
    adj_corp_ela_prof = revised_data[revised_data.columns.intersection(ela_prof)]
    adj_corp_ela_test = revised_data[revised_data.columns.intersection(ela_test)]

    ela_proficiency_sum = adj_corp_ela_prof.sum(axis=1)
    ela_test_sum = adj_corp_ela_test.sum(axis=1)

    revised_totals["Total|ELA Proficient %"] = ela_proficiency_sum / ela_test_sum

    adj_corp_math_prof = revised_data[revised_data.columns.intersection(math_prof)]
    adj_corp_math_test = revised_data[revised_data.columns.intersection(math_test)]

    math_proficiency_sum = adj_corp_math_prof.sum(axis=1)
    math_test_sum = adj_corp_math_test.sum(axis=1)

    revised_totals["Total|Math Proficient %"] = math_proficiency_sum / math_test_sum

    return revised_totals


def calculate_year_over_year(
    current_year: pd.Series, previous_year: pd.Series,
) -> npt.NDArray:
    """
    Calculates year_over_year differences, accounting for string representation
    ("***") of insufficent n-size (there is available data, but not enough of it
    to show under privacy laws).
      1) If both the current_year and previous_year values are "***" -> the result
        is "***".
      2) If the previous year is either NaN or "***" and the current_year is 0 (that
        is 0% of students were proficient) -> the result is "-***", which is a special
        flag used for accountability purposes (a "-***" is generally treated as a
        Did Not Meet Standard rather than a No Rating).
    Thus:
        if None in Either Column -> None
        if *** in either column -> ***
        if # -> subtract
        if first value = 0 and second value is *** -> -***
        if first value = 0 and second value is NaN -> -***

    Args:
        current_year (pd.Series): a series of current year values for all categories
        previous_year (pd.Series): a series of previous year values for all categories

    Returns:
        np.ndarray: Either the difference between the current and previous year
        values, None, or a string ("***").
    """
    return np.where(
        (current_year == 0) & ((previous_year.isna()) | (previous_year == "***")),
        "-***",
        np.where(
            (current_year == "***") | (previous_year == "***"),
            "***",
            np.where(  # type: ignore
                (pd.to_numeric(current_year, errors="coerce").isna())
                & (pd.to_numeric(previous_year, errors="coerce").isna()),
                None,
                np.where(  # type: ignore
                    (~pd.to_numeric(current_year, errors="coerce").isna())
                    & (pd.to_numeric(previous_year, errors="coerce").isna()),
                    None,
                    pd.to_numeric(current_year, errors="coerce")
                    - pd.to_numeric(previous_year, errors="coerce"),
                ),
            ),
        ),
    )


def round_nearest(data: pd.DataFrame, step: int) -> int:
    """
    Determine a tick value for a plotly chart based on the maximum value in a
    dataframe. The function divides the max valus by an arbitrarily determined
    "step" value (which can be adjusted to increase/decrease of ticks). It then:
      1) sets a baseline tick amount (50,000 or 500,000) based on the proportionate
        value.
      2) and then calculates a multipler that is the result of proportionate value
        divided by the baseline tick amount.
    Currently only used in finacial_analysis.py.

    Args:
        data (pd.DataFrame): pandas dataframe
        step (int): the "number" of ticks we ultimately want

    Returns:
        int: an integer representing the value of each tick
    """

    max_val = data.melt().value.max()

    x = max_val / step
    num = 500000 if x > 1000000 else 50000
    rnd = round(float(x) / num)
    multiplier = 1 if rnd < 1 else rnd

    return int(multiplier * num)


def round_percentages(percentages: list) -> list:
    """
    https://github.com/simondo92/round-percentages
    Given an iterable of float percentages that add up to 100 (or decimals that add up
    to 1), round them to the nearest integer such that the integers also add up to 100.
    Uses the largest remainder method.

    E.g. round_percentages([13.626332, 47.989636, 9.596008, 28.788024])
    -> [14, 48, 9, 29]

    Args:
        percentages (list): a list of floats

    Returns:
        list: a list of integers, rounded to whole numbers, adding up to 100
    """
    # if numbers are in decimal format (e.g. .57, .90) then the sum
    # of the numbers should bet at or near (1). To be safe we test
    # to see if sum is less than 2. If it is, we multiply all of
    # the numbers in the list by 100 (e.g., 57, 90)

    if sum(percentages) < 2:
        percentages = [x * 100 for x in percentages]

    result = []
    sum_of_integer_parts = 0

    for index, percentage in enumerate(percentages):
        whole, fractional = str(float(percentage)).split(".")
        integer = int(whole)
        decimal = int(fractional)

        result.append([integer, decimal, index])
        sum_of_integer_parts += integer

    result.sort(key=lambda x: x[1], reverse=True)
    difference = 100 - sum_of_integer_parts

    for percentage in result:
        if difference == 0:
            break
        percentage[0] += 1
        difference -= 1

    # order by the original order
    result.sort(key=lambda x: x[2])

    # return just the percentage
    return [percentage[0] for percentage in result]


def calculate_gradespan(data):
    grade_cols = [
        "Grade 3",
        "Grade 4",
        "Grade 5",
        "Grade 6",
        "Grade 7",
        "Grade 8",
        "Grade 9",
        "Grade 10",
        "Grade 11",
        "Grade 12",
    ]
        
    # Create a boolean mask of valid (non-null) data
    valid = data[grade_cols].notna()
    has_any = valid.any(axis=1)

    # 3. Find the first and last column names
    data['Low Grade'] = valid.idxmax(axis=1).where(has_any, np.nan)
    data['High Grade'] = valid.iloc[:, ::-1].idxmax(axis=1).where(has_any, np.nan)

    data[['Low Grade', 'High Grade']] = data[['Low Grade', 'High Grade']].replace("Grade ", "", regex=True)

    return data
    
    
def check_for_no_data(data: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """
    Takes a dataframe, finds the Years where all values are "***", nan, or none
    and turns the results into a single string listing the year(s) meeting the
    condition.

    Args:
        data (pd.DataFrame): dataframe of academic proficiency values

    Returns:
        data (pd.DataFrame) & string (str): a dataframe where the years of missing
            data (rows) have been dropped and a string of all years of missing data
    """

    tmp = data.copy()
    tmp["Year"] = tmp["Year"].astype(str)

    if "School Name" in tmp.columns:
        tmp = tmp.drop("School Name", axis=1)

    tmp = tmp.set_index("Year")

    # Identify and drop rows with no or insufficient data ("***" or NaN/None)
    # the nunique test will always be true for a single column (e.g., IREAD). so we
    # need to test one column dataframes separately
    if len(tmp.columns) == 1:
        # the safest way is to coerce all strings to numeric and then test for null
        tmp[tmp.columns[0]] = pd.to_numeric(tmp[tmp.columns[0]], errors="coerce")
        no_data_years = tmp.index[tmp[tmp.columns[0]].isnull()].values.tolist()

    else:
        no_data_years = tmp[
            tmp.apply(pd.Series.nunique, axis=1) == 1
        ].index.values.tolist()

    if no_data_years:
        data = data[~data["Year"].isin(no_data_years)]

        if len(no_data_years) > 1:
            string = ", ".join(no_data_years) + "."
        else:
            string = no_data_years[0] + "."
    else:
        string = ""

    return data, string


def check_for_insufficient_n_size(data: pd.DataFrame) -> str:
    """
    Takes a dataframe, finds the Categories and Years where the value is equal
    to "***"(insufficient n-size), and turns the results into a single string,
    grouped by year, where duplicates have one or more years in parenthesis.
    E.g., "White (2021, 2022); Hispanic, Multiracial (2019)"

    NOTE: This turned out to be more complicated that I thought. The below
    solution seems overly convoluted, but works. Felt cute, may refactor later.

    Args:
        data(pd.DataFrame): dataframe of academic proficiency values

    Returns:
        string (str): A single string listing all years (rows) for which there
            is insufficient data
    """

    #  returns the indices of elements in a tuple of arrays where the condition
    # is satisfied
    insufficient_n_size = np.where(data == "***")

    # creates a new dataframe from the respective indicies
    df = pd.DataFrame(
        np.column_stack(insufficient_n_size), columns=["Year", "Category"],
    )

    if len(df.index) > 0:
        # use map in conjunction with mask to replace the index values in the
        # dataframes with the Year and Category values
        df["Category"] = df["Category"].mask(
            df["Category"] >= 0,
            df["Category"].map(dict(enumerate(data.columns.tolist()))),
        )
        df["Year"] = df["Year"].mask(
            df["Year"] >= 0, df["Year"].map(dict(enumerate(data["Year"].tolist()))),
        )

        df["Category"] = df["Category"].str.replace(r"|.*$", "", regex=True)

        df = df.sort_values(by=["Year"], ascending=True)

        # Shift the Year column one unit down then compare the shifted column
        # with the non-shifted one to create a boolean mask which can be used
        # to identify the boundaries between adjacent duplicate rows. then take
        # the cumulative sum on the boolean mask to identify the blocks of rows
        # where the value stays the same
        c = df["Category"].ne(df["Category"].shift()).cumsum()

        # group the dataframe on the above identfied blocks and aggregate the
        # Year column using first and Message using .join
        df = df.groupby(c, as_index=False).agg(
            {"Category": "first", "Year": ", ".join},
        )

        # then do the same thing for year
        y = df["Year"].ne(df["Year"].shift()).cumsum()
        df = df.groupby(y, as_index=False).agg(
            {"Year": "first", "Category": ", ".join},
            )

        # reverse order of columns
        df = df[df.columns[::-1]]

        df["Year"] = "(" + df["Year"].astype(str) + ")"

        # Finally combine all rows into a single string.
        int_string = [", ".join(val) for val in df.astype(str).values.tolist()]
        df_string = "; ".join(int_string) + "."

        # clean up any extra commas
        df_string = df_string.replace(", (", " (")

    else:
        df_string = ""

    return df_string


def find_nearest(
    school_idx: pd.Index, values: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Based on https://stackoverflow.com/q/43020919/190597

    Used to find the nearest schools to the selected school.

    Takes a dataframe of schools and their Lat and Lon coordinates and the index
    of the selected school within that list. Calculates the distances of all schools
    in the dataframe from the lat/lon coordinates of the selected school using
    the scipy.spatial KDTree method, which is reasonably quick.

    Other (maybe faster) options:
    https://stackoverflow.com/questions/64996186/find-closest-lat-lon-observation-
        from-one-pandas-dataframe-for-each-observatio
    https://stackoverflow.com/questions/71553537/how-to-find-nearest-nearest-place-
        by-lat-long-quickly
    https://medium.com/bukalapak-data/geolocation-search-optimization-5b2ff11f013b
    https://stackoverflow.com/questions/57974283/retreiving-neighbors-with-geohash-
        algorithm

    Args:
        school_idx (pd.Index): the dataFrame index of the selected school
        data (pd.DataFrame): a dataframe of schools and their lat/lon coordinates

    Returns:
        index (np.ndarray) & distance (np.ndarray): an array of dataframe indexes
        and an array of distances (in miles)
    """
    data = values.copy()

    # number of schools to return (add 1 to account for the fact that the selected
    # school is included in the return set) - number needs to be high enough to
    # ensure there are enough left once non-comparable grades are filtered out.
    num_hits = 41

    # the radius of earth in miles. For kilometers use 6372.8 km
    R = 3959.87433

    # as the selected school already exists in the "data" df,
    # just pass in index and use that to find it
    for col in data.columns:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    # drop rows missing Lat/Lon data
    data = data.dropna(subset=["Lat", "Lon"], how="any")

    phi = np.deg2rad(data["Lat"])
    theta = np.deg2rad(data["Lon"])
    data["x"] = R * np.cos(phi) * np.cos(theta)
    data["y"] = R * np.cos(phi) * np.sin(theta)
    data["z"] = R * np.sin(phi)

    tree = spatial.KDTree(data[["x", "y", "z"]])

    # gets a list of the indexes and distances in the data tree that
    # match the [num_hits] number of "nearest neighbor" schools
    distance, index = tree.query(data.iloc[school_idx][["x", "y", "z"]], k=num_hits)

    return index, distance


def get_distance(
    school_idx: pd.Index, values: pd.DataFrame,
) -> tuple[np.ndarray, np.ndarray]:

    data = values.copy()

    num = len(data)

    # the radius of earth in miles. For kilometers use 6372.8 km
    R = 3959.87433

    # as the selected school already exists in the "data" df,
    # just pass in index and use that to find it
    for col in data.columns:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    # drop rows missing Lat/Lon data
    data = data.dropna(subset=["Lat", "Lon"], how="any")

    phi = np.deg2rad(data["Lat"])
    theta = np.deg2rad(data["Lon"])
    data["x"] = R * np.cos(phi) * np.cos(theta)
    data["y"] = R * np.cos(phi) * np.sin(theta)
    data["z"] = R * np.sin(phi)

    tree = spatial.KDTree(data[["x", "y", "z"]])

    # gets a list of the indexes and distances in the data tree that
    # match the [num_hits] number of "nearest neighbor" schools
    distance, index = tree.query(data.iloc[school_idx][["x", "y", "z"]], k=num)

    index_list = index[0].tolist()
    distance_list = distance[0].tolist()

    # TODO: Only do this when index_list is an actual list? Why is this being called
    # TODO: on a single school?
    # Match School ID with indexes
    closest_schools = pd.DataFrame()
    closest_schools["School ID"] = data[data.index.isin(index_list)]["School ID"]

    # Merge the index and distances lists into a dataframe
    distances = pd.DataFrame({"index": index_list, "Distance": distance_list})
    # distances = distances.set_index(list(distances)[0])  # noqa: ERA001
    distances = distances.set_index(next(iter(distances)))

    # Merge School ID with Distances by index
    return closest_schools.join(distances)


def calculate_comparison_school_list(
    selections: dict,
    schools: pd.DataFrame,
    grade_max: int,
) -> pd.DataFrame:

    school_id = selections["school_id"]
    type_tab = selections["type_tab"]
    k8_tab = selections["k8_tab"]
    gradespan = selections["grade_span"]
    
    # keep only schools which overlap a certain number of grades with
    # the selected school

    # "overlap" should be one less than the the number of grades that we want as a
    # minimum (a value of "1" means a 2 grade overlap, "2" means 3 grade overlap, etc.).
    overlap = 1

    schools = schools.replace({"Low Grade": {"PK": 0, "KG": 1}})
    schools["Low Grade"] = schools["Low Grade"].astype(int)
    schools["High Grade"] = schools["High Grade"].astype(int)

    # ensure the right grade span is being compared
    if type_tab == "k8Tab":
        school_low = gradespan[0]
        school_high = 8 if gradespan[1] > 8 else gradespan[1]

    elif type_tab == "hsTab":
        school_low = 9 if gradespan[0] < 9 else gradespan[0]
        school_high = gradespan[1] if gradespan[1] < 12 else 12
    else:
        school_low = gradespan[0]
        school_high = gradespan[1]

    # In order to fit within the distance parameters, the tested school must:
    #   a) have a low grade that is less than or equal to the selected school
    #      and a high grade minus the selected school's low grade that is
    #      greater than or eqaul to the overlap; or
    #   b) have a low grade that is greater than or equal to the selected
    #      school and a high grade minus the tested school's low grade that
    #      is greater than or equal to the overlap.
    # Examples -> assume a selected school with a gradespan of 5-8:
    #   1) a school with grades 3-7 [match]: low grade is less than selected
    #      school's low grade and high grade (7) minus selected school low grade
    #      (5) is greater (2) than the overlap (1).
    #   2) a school with grades 2-5 [No match]: low grade is less than selected
    #      school's low grade but high grade (5) minus selected school low grade (5)
    #      is not greater (0) than the overlap (1). In this case while there is an
    #      overlap, it is below our threshold (2 grades).
    #   3) a school with grades 6-12 [match]: low grade is higher than selected
    #      school's low grade and high grade (12) minus the tested school low grade
    #      (5) is greater (7) than the overlap (1).
    #   4) a school with grades 3-4 [No match]: low grade is lower than selected
    #      school's low grade, but high grade (4) minus the selected school's low
    #      grade (5) is not greater (-1) than the overlap (1).

    schools = schools.loc[
        (
            (schools["Low Grade"] <= school_low)
            & (schools["High Grade"] - school_low >= overlap)
        )
        | (
            (schools["Low Grade"] >= school_low)
            & (school_high - schools["Low Grade"] >= overlap)
        ),
        :,
    ]

    schools = schools.reset_index(drop=True)

    # if on ireadTab, further filter out schools that do not have grade 3    
    if type_tab == "k8Tab" and k8_tab == "ireadTab":
        schools = schools[schools["Low Grade"] <= 3]

    # find the comparison school list
    school_idx = schools[schools["School ID"] == school_id].index

    # NOTE: This should never ever happen because we've already determined
    # that the school exists in the check above. However, it did happen once,
    # somehow, so we leave this in here just in case.
    if school_idx.size == 0:
        return [], [], []

    # kdtree spatial tree function returns two np arrays: an array of
    # indexes and an array of distances
    index_array, dist_array = find_nearest(school_idx, schools)

    index_list = index_array[0].tolist()
    distance_list = dist_array[0].tolist()

    # Match School ID with indexes
    closest_schools = pd.DataFrame()

    closest_schools["School ID"] = schools[schools.index.isin(index_list)]["School ID"]

    # Merge the index and distances lists into a dataframe
    distances = pd.DataFrame({"index": index_list, "y": distance_list})
    # distances = distances.set_index(list(distances)[0])  # noqa: ERA001
    
    distances = distances.set_index(next(iter(distances)))

    # Merge School ID with Distances by index
    combined = closest_schools.join(distances)

    # Merge the original df with the combined distance/SchoolID df
    # (essentially just adding School Name)
    comparison_set = pd.merge(combined, schools, on="School ID", how="inner")
    comparison_set = comparison_set.rename(columns={"y": "Distance"})

    # limit maximum dropdown to the [n] closest schools
    num_schools_expanded = grade_max
    
    comparison_set = comparison_set.sort_values(by=["Distance"], ascending=True)

    comparison_set = comparison_set.head(num_schools_expanded)

    # convert for comparison dropdown
    return comparison_set[["School ID", "School Name"]].to_dict(
        "records",
    )
