// Indiana Public School Academic Dashboard
// chart processing functions
// author:   jbetley (https://github.com/jbetley)
// version:  .9901
// date:    11/30/26

 async function getDemographicData(select) {

   const fetchedData = await fetch(`${window.origin}/demographic`, {
      method: "POST",
         credentials: "include",
         cache: "no-cache",
         headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
      },
      body:JSON.stringify(select)})
      .then(response=>{
         if (response.ok) {
            return response.json()
         } else {
            alert("Network Error: Could not load data.")
         }
      });
 
   return fetchedData[0];
};

 async function getAcademicInfoData(select) {

   const fetchedData = await fetch(`${window.origin}/academic`, {
      method: "POST",
      credentials: "include",
      cache: "no-cache",
      headers: {
         Accept: "application/json",
         "Content-Type": "application/json",
      },
      body:JSON.stringify(select)})
      .then(response=>{
         if (response.ok) {
            return response.json()
         } else {
            alert("Network Error: Could not load data.")
         }
      });

   return fetchedData[0];
};

 async function getAcademicAnalysisData(select) {

   const fetchedData = await fetch(`${window.origin}/academic`, {
      method: "POST",
      credentials: "include",
      cache: "no-cache",
      headers: {
            "Content-type": "application/json",
            "Accept": "application/json"
      },
      body:JSON.stringify(select)})
      .then(response=>{
         if (response.ok) {
            return response.json()
         } else {
            alert("Network Error: Could not load data.")
         }
      });
   
   return fetchedData[0];
};


async function loadComparisonSchools(select) {

   const comparisonSchoolList = await fetch(`${window.origin}/where`, {
      method: "POST",
      headers: {
            "Content-type": "application/json",
            "Accept": "application/json"
      },
      body:JSON.stringify(select)})
      .then(response=>{
         if (response.ok) {
            return response.json()
         } else {
            alert("Network Error: Could not load data.")
         }
      });

   return comparisonSchoolList;
};

// async function getAvailableYears(select) {
//    const yearData = await fetch(`${window.origin}/years`, {
//       method: "POST",
//          credentials: "include",
//          cache: "no-cache",
//          headers: {
//             Accept: "application/json",
//             "Content-Type": "application/json",
//       },
//       body:JSON.stringify(select)})
//       .then(response=>{
//          if (response.ok) {
//             return response.json()
//          } else {
//             alert("Network Error: Could not load data.")
//          }
//       });

//    return yearData
// };