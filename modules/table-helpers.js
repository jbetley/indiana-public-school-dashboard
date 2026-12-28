// Indiana Public School Academic Dashboard
// table processing functions
// author:   jbetley (https://github.com/jbetley)
// version:  0.9901
// date:     11.30.26  


// Academic Info Tables
function getTableData(data, category, subject, state) {
    // academic info data comes in as an array of objects for a single 
    // selected school, with each object representing a single year of data.
    // Final table format is category names on the left with years years as
    // column names.
  
    const k8Tab = state.k8_tab;       // ilearn/iread
    const hsTab = state.hs_tab;       // grad/sat
    const typeTab = state.type_tab;   // ONLY RELEVANT FOR K12
    const gradeSpan = state.grade_span;
    // const schoolType = state.school_type;
    // const schoolSubtype = state.school_subtype;
  
    let proficienctSuffix;
    let testedSuffix;
  
    let schoolType,
    hasGrade3 = false;

    if (gradeSpan[1] < 9) {
      schoolType = "k8"
    } else if (gradeSpan[0] >= 9) {
      schoolType = "hs"
    } else if (gradeSpan[0] < 9 && gradeSpan[1] >=9) {
      schoolType = "k12"
    };

    if (gradeSpan[0] <= 3 && gradeSpan[1] >= 3) {
      hasGrade3 = true
    };
    // if (
    //   schoolType == "K8" ||
    //   (schoolType == "K12" && typeTab == "k8Tab")
    // ) {
    // if (
    //   (gradeSpan[1] < 9) || ((gradeSpan[0] < 9 && gradeSpan[1] >=9) && typeTab == "k8Tab")
    // ) {
    
      if (schoolType == "k8" || (schoolType == "k12" && typeTab == "k8Tab")) {
              
      // if (k8Tab == "ireadTab" && schoolSubtype != "MS") 
      if (
        k8Tab == "ireadTab" && hasGrade3
      ) {
        proficienctSuffix = "Pass N";
        testedSuffix = "Test N";
      } else {
        proficienctSuffix = "Total Proficient";
        testedSuffix = "Total Tested";
      }
    }
    // else if (
    //   schoolType == "HS" ||
    //   (schoolType == "K12" && typeTab == "hsTab")
    // )
    // {
    // else if (
    //   (gradeSpan[1] >= 9) || ((gradeSpan[0] < 9 && gradeSpan[1] >=9) && typeTab == "hsTab")
    // ) { 
    else if (schoolType == "hs" || (schoolType == "k12" && typeTab == "hsTab")) {      
      if (hsTab == "gradTab") {
        proficienctSuffix = "Graduates";
        testedSuffix = "Cohort Count"; 
      }
      else {
        proficienctSuffix = "At Benchmark";
        testedSuffix = "Total Tested"; 
      }
    }
  
    const categoryProficient = [];
    const categoryTested = [];
  
    for (let a = 0; a < category.length; a++) {
      if (subject == "Graduation") {
        categoryProficient.push(category[a] + "|" + proficienctSuffix);
        categoryTested.push(category[a] + "|" + testedSuffix);
      }
      else {
        categoryProficient.push(category[a] + "|" + subject + " " + proficienctSuffix);
        categoryTested.push(category[a] + "|" + subject + " " + testedSuffix);
      }
    }
  
    let filteredData = []
    // var noneTested = []
    // var insufficientN = []
  
    for (let i = 0; i < data.length; ++i) {
  
      let eachYear = {}
      // let eachNoneTested = {}
      // let eachinsufficientN = {}
  
      if (data[i] != undefined) {
  
        for (let a = 0; a < category.length; a++) {
  
          let proficient = categoryProficient[a];
          let tested = categoryTested[a]; 
          let proficiency = category[a]
  
          // if tested value is greater than 0 and not NaN - calculate Proficiency
          if (Number(data[i][tested]) > 0 && Number(data[i][tested]) == Number(data[i][tested])) {
            
            let testedCategory = tested.split("|")[0] + " N-Size";
  
            if (data[i][proficient] == "***") {
              eachYear[proficiency] = "***"
              eachYear[testedCategory] = data[i][tested]
            }
            else {
              result = calcProficiency(data[i], proficient, tested)
              eachYear[proficiency] = result
              eachYear[testedCategory] = data[i][tested]
            };
          }
        };
      }
      else {
        console.log("ERROR")
      }
  
      // add relevant year to obj and then push to array
      eachYear["Year"] = data[i]["Year"]
      filteredData.push(eachYear);
      // noneTested.push(eachNoneTested);
      // insufficientN.push(eachinsufficientN);
      };
  
      let finalData = []
  
      for (let b = 0; b < category.length; b++) {
        let yearData = {}
  
        for (let c = 0; c < filteredData.length; c++) {
  
          if (category[b] in filteredData[c]) {
            const filterYear = filteredData[c].Year;
            const filterCategory = filteredData[c][category[b]];
            const filterNsize = filteredData[c][category[b] + " N-Size"];
            yearData[filterYear] = [filterCategory, filterNsize];
          }
  
        }
        if (Object.keys(yearData).length != 0) {
          yearData["Category"] = category[b]
          finalData.push(yearData)
        }
      }
  
    return finalData
};


function getAnalysisData(data, category, subject, selection, colors) {
    // Analysis Data Format - Single Year
    // Black|ELA: 0.015873015873015872
    // White|ELA: 0.013333333333333334
    // Hispanic|ELA: 0.0273972602739726
    // School Name: "Schooly McSchool1"
  
    // academic analysis data - single year - comes in as an array of objects
    // for multiple schools, each representing a single year of data. Final
    // table format is school names on the left with categories as column names. 
  
  // TODO: Catch empty data here?
    const schoolID = selection.school_id
    const schoolName = data.find(d => d["School ID"] === schoolID)["School Name"];
  
    const k8Tab = selection.k8_tab
    const hsTab = selection.hs_tab
    const typeTab = selection.type_tab
  
    let proficienctSuffix;
    let testedSuffix;
    
    if (typeTab == "k8Tab") {
      if (k8Tab == "ireadTab" || subject == "IREAD") {
  
        proficienctSuffix = "Pass N";
        testedSuffix = "Test N";
      }
      else {
        proficienctSuffix = "Total Proficient";
        testedSuffix = "Total Tested";
      }
    }
    else if (typeTab == "hsTab") {
      
      if (hsTab == "gradTab") {
        proficienctSuffix = "Graduates";
        testedSuffix = "Cohort Count"; 
      }
      else {
        proficienctSuffix = "At Benchmark";
        testedSuffix = "Total Tested"; 
      }
    }
  
    // identify string of data for school
    // 1) loop through subject|category proficient % - any value that is 
    //    either *** or not existent goes in: "Selected school has insufficient
    //    n-size or no data for: [list of categoires]" string.
    // 2) get list of school categories remaining and drop all other categories
    //    from ALL objects
    // 3) go through other schools, any remaining categories that are either
    //    "***"" or non-existent goes in: "Schools with insufficient n-size or
    // no data: school name (category(ies))" string.
    const categoryProficient = [];
    const categoryTested = [];
  
    for (let a = 0; a < category.length; a++) {
      if (subject == "Graduation") {
        categoryProficient.push(category[a] + "|" + proficienctSuffix);
        categoryTested.push(category[a] + "|" + testedSuffix);
      }
      else {
        categoryProficient.push(category[a] + "|" + subject + " " + proficienctSuffix);
        categoryTested.push(category[a] + "|" + subject + " " + testedSuffix);
      }
    }
  
    let filteredData = []
  
    for (let i = 0; i < data.length; ++i) {
  
      let eachYear = {}
  
      if (data[i] != undefined) {
  
        for (let a = 0; a < category.length; a++) {
  
          let proficient = categoryProficient[a];
          let tested = categoryTested[a]; 
          let proficiency = category[a]
  
          if (data[i][tested] == "***" || data[i][proficient] == "***") {
            eachYear[proficiency] = "***"
          }
          else if (
            Number(data[i][tested]) > 0 && Number(data[i][tested])
            == Number(data[i][tested])
          ) {
            result = calcProficiency(data[i], proficient, tested)
            eachYear[proficiency] = result
          }
        };
      }
      else {
        // TODO: HANDLE ERROR BETTER HERE
        console.log("ERROR")
      }
  
      // add relevant year to obj and then push to array
      eachYear["School Name"] = data[i]["School Name"]
      filteredData.push(eachYear);
    };

    // Find all categories (keys) with insufficent data to display in the chart
    // e.g., no data or a mix of "***" and no data

    // #1) the category is missing entirely
    const allKeys = [...new Set(filteredData.flatMap(Object.keys))];
    const missingCategory = category.filter(item => !allKeys.includes(item))

    // #2) the category is a mix of *** and no data
    const target = "***";

    const matchingKeysLenient = allKeys.filter(key =>
      filteredData.every(obj => !Object.hasOwn(obj, key) || obj[key] === target)
    );

    const missingCategories2 = [...matchingKeysLenient, ...missingCategory].sort((a, b) => a.localeCompare(b))


    // NOTE: THis along with the filterKeys() function below filters out categories
    // where the "school" has no data
    // let originalData = structuredClone(filteredData);
    // let schoolColumns = Object.keys(
    //   filteredData.find(d => d["School Name"] === schoolName)
    // );

// TODO: Is this necessary?
    // // use this data copy to test for sets with all insufficiency
    // let schoolDataObject = filteredData.find(o => o["School Name"] === schoolName);
    // delete schoolDataObject["School Name"];
  
    // const allInsufficient = Object.values(schoolDataObject)
    //   .every((value) => value === "***");
// TODO: Is this necessary?

    // let finalData;
    // if (allInsufficient == true) {
    //   finalData = [];
    // }
    // else {

      // NOTE: This filters out categories where the school has no data, but other
      // comparison schools might
      // let academicData = filterKeys(originalData, schoolColumns)

    // Add color as separate column to table
    let finalData = filteredData.map(item1 => {   // academicData
      const matchingItem = colors.find(item2 => item2.school === item1["School Name"]);
      if (matchingItem) {
        return { ...item1, Color: matchingItem.color };
      } else {
        return item1;
      }
    });
  
    // Get a list of the categories where school has no data
    // let schoolCategories = schoolColumns.filter(i => i !== "School Name");
    // let missingCategories = category.filter((e) => !schoolCategories.includes(e));
    
    finalData.push(missingCategories2)
    // }

    return finalData
};


function createAnalysisTable(data, tableID) {
  let keys = Object.keys(data.reduce(function(result, obj) {
     return Object.assign(result, obj);
  }, {}));

  // Move "Category" to front of Array (and remove color from cols)
  keys = keys.filter(item => item != "School Name" && item != "Color");
  keys.unshift("School Name")

  let columns = keys.map(field => ({field}));

  // TODO: Eventually add N-Size - need different algo than infoTable
  // TODO: Adjust size of category depending on number of cols
  // cell-renderer adds the appropriately colored sqaure in front of school name
  columns.forEach(function(e) {
    if (e.field == "School Name") {
      e.cellRenderer = function(params) {
        let name = params.value;
        let color = params.data.Color
        let cellValue = 
        `<span style='font-size: 1em; color:${color};'><i class='fa fa-square center-icon'></i></span>&nbsp&nbsp${name}`;
        return cellValue;
    }
      e.headerName = "",
      e.valueFormatter = "";
      e.resizable = false;
      e.autoHeight = true;
      e.wrapText = true;
      e.minWidth = 260;
      e.maxWidth = 270;
      e.cellClass = "ag-left-aligned-cell";
      e.headerClass = "text-center",
      e.cellStyle = {fontSize: '10px'}
     }
    else {
      e.valueFormatter = basicPercentageFormatter;
      e.flex = 1;
      e.wrapHeaderText = true;
      e.resizable = false;
      e.cellClass = "ag-center-aligned-cell";
      e.headerClass = "text-center";
    }
  });

  let options = {
     columnDefs: columns,
     rowData: data,
     gridId: tableID,
     domLayout : "autoHeight",
  };
  return options
};


function createInfoTable(data, tableID) {
  
  let keys = Object.keys(data.reduce(function(result, obj) {
     return Object.assign(result, obj);
  }, {}));

  // Move "Category" to front of Array
  keys = keys.filter(item => item != "Category");
  keys.unshift("Category")

  let columns = keys.map(field => ({field}));

  columns.forEach(function(e) {

     if (e.field == "Category") {
        e.valueFormatter = "";
        e.resizable = false;
        e.autoHeight = true;
        e.wrapText = true;
        e.minWidth = 80;
        e.maxWidth = 90;
        e.cellClass = "ag-left-aligned-cell";
        e.headerClass = "text-center";
     }
     else {
        e.valueFormatter = infoPercentageFormatter;
        e.flex = 1;
        e.resizable = false;
        e.cellClass = "ag-center-aligned-cell";
        e.headerClass = "text-center";
        e.tooltipValueGetter = function(params) {  
          if (params.value == undefined) 
            { return "N-Size: \u2014" }
          else { return `N-Size: ${params.value[1]}` }
        };
        e.headerTooltip = "Category N-Size";
     }
  });

  let options = {
     columnDefs: columns,
     rowData: data,
     gridId: tableID,
     tooltipShowDelay: 0,
     enableBrowserTooltips: false
  };
  return options
};


// Demographic Page
function createBasicTable(data, tableID) {
    let keys = Object.keys(data.reduce(function(result, obj) {
      return Object.assign(result, obj);
    }, {}))

    // Move "Category" to front of Array
    keys = keys.filter(item => item != "Category");
    keys.unshift("Category")

    let columns = keys.map(field => ({field}));

    columns.forEach(function(e) {
        if (e.field == "Category") {
            e.valueFormatter = "";
            e.resizable = false;
            e.autoHeight = true;
            e.wrapText = true;
            e.minWidth = 140;
            e.maxWidth = 140;
            e.cellClass = "ag-left-aligned-cell";
            e.headerClass = "text-center";
        }
        else {
            e.valueFormatter = basicPercentageFormatter;
            e.flex = 1;
            e.resizable = false;
            e.cellClass = "ag-center-aligned-cell";
            e.headerClass = "text-center";
        }
      })
      let options = {
        columnDefs: columns,
        rowData: data,
        gridId: tableID,
        tooltipShowDelay: 0,
        enableBrowserTooltips: false
      }
    return options
};


function createEnrollmentTable(data) {

  let keys = getKeys(data);
  let columns = keys.map(field => ({field}));

  columns.forEach(function(e) {
      if (e.field == "grade") {
        e.valueFormatter = "";
        e.resizable = false;
        e.autoHeight = true;
        e.wrapText = true;
        e.minWidth = 120;
        e.maxWidth = 150;
        e.cellClass = "ag-center-aligned-cell-with-border";
        e.headerClass = "text-center";
      }
      else {
        e.flex = 1;
        e.resizable = false;
        e.cellClass = "ag-center-aligned-cell";
        e.headerClass = "text-center";
      }
  });

  let options = {
      columnDefs: columns,
      rowData: data,
      getRowStyle: params => {
        // add border-top to last row
        if (params.node.rowIndex === params.node.parent.allLeafChildren.length-1) {
            return { 
              borderTop: "1px solid steelblue"
            };
        };
    }
  };

  return options
};


// initializes an "empty" table - run on page load
// function initializeTable(tableID) {

//   keys = ["Category", "2020", "2021", "2022", "2023", "2024"];
//   data = [
//     {
//       "Category": "",
//       "2020": "",
//       "2021": "",
//       "2022": "",
//       "2023": "",
//       "2024": ""                      
//     }
//   ];

//   let columns = keys.map(field => ({field}));
  
//   columns.forEach(function(e) {
//      if (e.field == "Category") {
//         e.valueFormatter = "";
//         e.resizable = false;
//         e.autoHeight = true;
//         e.wrapText = true;
//         e.minWidth = 80;
//         e.maxWidth = 90;
//         e.cellClass = "ag-left-aligned-cell";
//         e.headerClass = "text-center";
//      }
//      else {
//         e.valueFormatter = basicPercentageFormatter;
//         e.flex = 1;
//         e.resizable = false;
//         e.cellClass = "ag-center-aligned-cell";
//         e.headerClass = "text-center";
//      }
//   });

//   let options = {
//     columnDefs: columns,
//     rowData: data,
//     gridId: tableID,
//     domLayout : "autoHeight",
//     tooltipShowDelay: 0,
//     enableBrowserTooltips: false
//   };
//   return options
// };
