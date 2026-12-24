// Indiana Public School Academic Dashboard
// d3.js utility functions
// author:   jbetley (https://github.com/jbetley)
// version:  1.0
// date:     12.21.26


/**
   * wrap text in d3 chart - see https://bl.ocks.org/mbostock/7555321
   * modified to: 1) add 'x' dimension; 2) remove pane class to ensure that
   * getComputedTextLength() works if text is initially rendered behind a tab
   * @param {String} text
   * @param {Number} width
**/
function wrap(text, width) {
  text.each(function() {

    let text = d3.select(this),
      words = text.text().split(/\s+/).reverse(),
      word,
      line = [],
      lineNumber = 0,
      lineHeight = 1.1,
      x = text.attr("x"),
      y = text.attr("y"),
      dy = parseFloat(text.attr("dy") || 0),
      tspan = text.text(null).append("tspan").attr("x", x).attr("y", y)
        .attr("dy", dy + "em");

    let tabs = d3.selectAll('div.tab-pane').classed('tab-pane', false);

    while (word = words.pop()) {
      line.push(word);
      tspan.text(line.join(" "));

      if (tspan.node().getComputedTextLength() > width) {
        line.pop();
        tspan.text(line.join(" "));
        line = [word];

        // NOTE: This appears to be a kludge to get words to split evenly-
        // no idea what early me was doing here, but it works
        let dyTmp;
        
        if (lineNumber == 1) {
          dyTmp = (++lineNumber * lineHeight) + dy -.9
        }
        else {
          dyTmp = ++lineNumber * lineHeight + dy +.1
        }

        tspan = text.append("tspan").attr("x", x).attr("y", y)
          .attr("dy", dyTmp + "em").text(word);
      } 
    }
    tabs.classed('tab-pane', true);
  });
};

/**
   * gets the approximate width of text in pixels as it is rendered
   * on the DOM
   * @param {String} text
   * @param {String} font
   * @return {Number}
**/
function getTextWidthDOM(text, font) {
  const span = document.createElement("span");
  span.style.font = font;
  span.style.visibility = "hidden";
  span.style.position = "absolute";
  span.style.whiteSpace = "nowrap"; // Prevent line wrapping
  span.textContent = text;

  document.body.appendChild(span);
  const width = span.getBoundingClientRect().width;
  document.body.removeChild(span);

  return width;
}

/**
   * positions horizontal legend components (rect + text), see: 
   *  https://stackoverflow.com/questions/13954489/how-to-create-a-horizontal-legend-with-d3-js
   * @param {String} data
   * @param {Number} position
   * @param {Number} textOffset
   * @param {Number} avgFontWidth
   * @return {Number}
**/
function legendXPositionText(data, position, textOffset, avgFontWidth) {
  return legendXPosition(data, position, avgFontWidth) + textOffset;
}

function legendXPosition(data, position, avgFontWidth) {

  let labelWidth = 15;
  if (position == 0) {
    return 0;
  } else {
    var xPosition = 0;
    for (i = 0; i < position; i++) {
// TODO: Why data[i].length used to work but doesnt now- is "1 *" sufficient?
      // console.log(data[i].length)
      xPosition += (1 * avgFontWidth + labelWidth); //data[i].length
    }
    return xPosition;
  }
}


// get width of text before the item has been rendered
// otherwise can use getComputedTextLength()
// https://stackoverflow.com/questions/29031659/calculate-width-of-text-
// before-drawing-the-text
var BrowserText = (function () {
  var canvas = document.createElement('canvas'),
      context = canvas.getContext('2d');

    /**
     * Measures the rendered width of arbitrary text given the font size 
     * and font face
     * @param {string} text The text to measure
     * @param {number} fontSize The font size in pixels
     * @param {string} fontFace The font face ("Arial", "Helvetica", etc.)
     * @returns {number} The width of the text
     **/

    function getWidth(text, fontSize, fontFace) {
        context.font = fontSize + 'px ' + fontFace;
        return context.measureText(text).width;
    }
    return {
        getWidth: getWidth
    };
})();


// converts RGB values to their hex equivalent
const rgbToHex = (r, g, b) => '#' + [r, g, b].map(x => {
  const hex = x.toString(16)
  return hex.length === 1 ? '0' + hex : hex
}).join('')
