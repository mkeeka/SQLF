const hostName = window.hostName;
const environment = window.environment;
const userIsLoggedIn = window.userIsLoggedIn;
const authHosts = window.authHosts;
var qData = "";
var aData = "";
let quizSocket = null;
let username = "";
let correctAnswerText = "";

// Redirect if not authorised
if(!authHosts.includes(hostName)) {
	window.location.pathname = '/home/';
}
else {
	initializeWebSocket();
}

function initializeWebSocket() {
	// Using secure websockets in production, insecure in development
	const protocol = environment === 'production' ? 'wss://' : 'ws://';
	quizSocket = new WebSocket(protocol + window.location.host + '/ws/polls/' + hostName + '/?type=student');

	quizSocket.onopen = function () {
		console.log("WebSocket connected successfully");
	};

	quizSocket.onmessage = function (e) {
		console.log("Received message: ", e.data);
		var data = JSON.parse(e.data);
		
		if(data.type === "reloadStudent"){
			console.log("Loading");
			data = data.quiz;
		}

		if (data.type === "qANDa") {
			if (data.is_latex){
				console.log("Latex");
			}
			
			qData = data.qData;
			aData = data.aData;
			const questionElement = document.getElementById('question');
			// Render LaTeX
			if (data.is_latex){
				questionElement.style.display = "none";
				// questionElement.innerHTML = `\\( ${qData} \\)`;
				// questionElement.classList.add("latex");
				// if (window.MathJax) {
				// 	console.log("MathJax:", window.MathJax);
				// 	MathJax.typesetPromise([questionElement]).then(() => {
				// 		console.log("MathJax re-rendered successfully.");
				// 	}).catch((err) => console.error("MathJax error:", err));
				// }
			} else {
				questionElement.style.display = "block";
				questionElement.textContent = qData;
			}

			// MCQ Handling
			if (aData.question_type === "MCQ") {
				document.getElementById("mcqContainer").style.display = "block";
				document.getElementById("dragDropContainer").style.display = "none";
				document.getElementById("writtenContainer").style.display = "none";
				renderMCQOptions(aData.options, aData, data);
			} 
			// DRAG AND DROP Handling
			else if (aData.question_type === "DRAG_DROP") {
				document.getElementById("mcqContainer").style.display = "none";
				document.getElementById("dragDropContainer").style.display = "block";
				document.getElementById("writtenContainer").style.display = "none";
				document.getElementById("incompleteSentence").textContent = data.aData.incomplete_sentence;
				document.getElementById("submitDragDropAnswer").style.display = "block";
				renderDragAndDrop(aData);
			}
			// WRITTEN ANSWER Handling
			else if (aData.question_type === "WRITTEN") {
				document.getElementById("mcqContainer").style.display = "none";
				document.getElementById("dragDropContainer").style.display = "none";
				document.getElementById("writtenContainer").style.display = "block";
				document.getElementById("writtenAnswer").value = "";
			}
		}	

		// Show Correct Answer
		else if (data.type === "showCorrectAnswer") {
			
			let correctAnswerDisplay = document.getElementById("correctAnswerDisplay");
			
			if (data.showAnswer) {
				if (document.getElementById("mcqContainer").style.display === "block" ){

					var correctAnswer = [];

					// Marking up LaTeX answers accordingly
					for (let i = 0; i < aData.correct_options.length; i++) {
						let index = aData.correct_options[i] - 1;
						let element;
						
						if (aData.latex_answers[index]) {
							console.log("Latex answer: ", aData.options[index]);
							element = `\\( ${aData.options[index]} \\)`;
						} else {
							console.log("Non-latex answer: ", aData.options[index]);
							element = aData.options[index];
						}

						correctAnswer.push(element);
					}

					console.log("Correct Answer: ", correctAnswer);

					// Standard MCQ display
					correctAnswerDisplay.innerHTML = `<span style="color: #ffedd8 !important; font-size: 32px !important;">Correct Answer:</span><br><span style="display: block; font-size: 30px !important; max-width: 90% !important; word-wrap: break-word; white-space: normal;">${correctAnswer}</span>`;
					correctAnswerDisplay.classList.add("latex");
					if (window.MathJax) {
						console.log("MathJax:", window.MathJax);

						MathJax.typesetPromise([correctAnswerDisplay]).then(() => {
							console.log("MathJax re-rendered successfully.");
						}).catch((err) => console.error("MathJax error:", err));
					}
					correctAnswerDisplay.style.display = "block";
				}
				else if (document.getElementById("dragDropContainer").style.display === "block") {

					//renderDragAndDrop({ incomplete_sentence: data.correctAnswer, draggable_words: [] });

					// Update drop zones with the correct answer
					let dropZones = document.querySelectorAll(".dropZone");
					let correctWords = Array.isArray(data.correctAnswer) ? data.correctAnswer : data.correctAnswer.split(" ");

					for (let index = 0; index < correctWords.length; index++) {
						if (dropZones[index]) {
							if (dropZones[index].textContent === correctWords[index]) {
								dropZones[index].style.backgroundColor = "#59ff00";
							}
							else {
								dropZones[index].style.backgroundColor = "#ff5900";
							}
							dropZones[index].textContent = correctWords[index];
							dropZones[index].style.color = "#774936";
							dropZones[index].style.paddingTop = "5px";  
							dropZones[index].style.paddingBottom = "10px";  
							dropZones[index].style.paddingLeft = "10px";  
							dropZones[index].style.paddingRight = "10px";  
							dropZones[index].style.border = "none"; 
							dropZones[index].style.border = "2px solid #774936";
						}
					}
				} 
				else  {
					// TODO: What even is this?
					if (data.correctAnswer && data.correctAnswer.trim() !== "") {
						correctAnswerDisplay.textContent = "Example Answer: " + data.correctAnswer;
						correctAnswerDisplay.style.display = "block";
					} 
					else {
						correctAnswerDisplay.style.display = "none"; 
					}
				}
			} 
			else {
				//Dont show answer
				correctAnswerDisplay.style.display = "none";
				if (document.getElementById("dragDropContainer").style.display === "block") {
					let dropZones = document.querySelectorAll(".dropZone");
					for (let dropZone of dropZones) {
						dropZone.textContent = ""; 
						dropZone.style.backgroundColor = ""; 
					}
				}
			}
		}

		else if (data.type === 'redirect') { 
			window.location.href = data.url;
		}

		else if (data.type === 'redirectSingle') {
			if (data.username === username) {
				window.location.href = data.url;
			}
		}
	
		else if (data.type === 'username') {
			usernameElement = document.getElementById('username');
			username = data.username;
			// const roomTitleElement = document.getElementById('roomTitle');
			if (username) {
				usernameElement.textContent = data.username;
			}
			// if (roomTitleElement) {
			// 	roomTitleElement.textContent = "Quiz Room hosted by: " + data.hostName;
			// }
		}

		else if (data.type === 'guestStatus') {
			if (!data.allow_guests && !userIsLoggedIn) {
				alert("Guests are not allowed in this room. Please log in to continue. Redirecting to home page...");
				window.location.href = '/home/';
			}
		}
	};

	quizSocket.onclose = function () {
		console.warn('WebSocket closed unexpectedly, attempting to reconnect...');
		setTimeout(initializeWebSocket, 3000);
	};
}

// Render MCQ options
function renderMCQOptions(options, qData, data) {
	let radioDiv = document.getElementById('radioAnswers');
	
	radioDiv.innerHTML = "";
	options.forEach((option, index) => {
		if(qData.latex_answers[index]){
			option = `\\( ${option} \\)`;
			radioDiv.innerHTML += `
				<p id="latex-option-${index}">
					<input type="radio" name="options" value="${index+1}">
					${option}
				</p>
			`;
			
			const tmp = document.getElementById(`latex-option-${index}`);
			tmp.classList.add("latex");
			if (window.MathJax) {
				console.log("MathJax:", window.MathJax);
			
				MathJax.typesetPromise([tmp]).then(() => {
					console.log("MathJax re-rendered successfully.");
				}).catch((err) => console.error("MathJax error:", err));
			}
		}else{
			radioDiv.innerHTML += `
				<p id="option-${index}">
					<input type="radio" name="options" value="${index+1}">
					${option}
				</p>
			`;
		}
	});
}

function renderDragAndDrop(qData) {
	let sentenceContainer = document.getElementById("incompleteSentence");
	let dragContainer = document.getElementById("draggableWordsContainer");

	dragContainer.innerHTML = ""; 
	let sentence = qData.incomplete_sentence;

	// The following chunk replaces every "___" in the sentence with a drop zone
	let dropIndex = 0;
	// let modifiedSentence = sentence.replace(/___/g, function() {
	// 	return `<span class="dropZone" id="dropZone-${dropIndex++}" 
	// 			style="border: 2px dashed red; min-width: 60px; min-height: 30px;
	// 					display: inline-block; color: #774936 !important; margin: 5px; text-align: center;
	// 					padding: 5px; background-color: #ffedd8 !important;">
	// 			</span>`;
	// });
	let modifiedSentence = sentence.replace(/___/g, function() {
		return `<span class="dropZone" id="dropZone-${dropIndex++}"></span>`;
	});


	// make the container display the modified sentence	
	sentenceContainer.innerHTML = modifiedSentence;

	// Add the draggable words
	qData.draggable_words.forEach(word => {
		let wordDiv = document.createElement("div");
		wordDiv.setAttribute("id", "options");
	
		// wordDiv.textContent = `\\( ${word} \\)`;

		// const tmp = wordDiv;
		// if (window.MathJax) {
		// 	console.log("MathJax:", window.MathJax);
		//
		// 	MathJax.typesetPromise([tmp]).then(() => {
		// 		console.log("MathJax re-rendered successfully.");
		// 	}).catch((err) => console.error("MathJax error:", err));
		// }
	
		wordDiv.textContent = word;
		wordDiv.classList.add("draggable");
		wordDiv.setAttribute("draggable", "true");

		// Style
		// wordDiv.style.border = "2px solid black";
		// wordDiv.style.padding = "10px";
		// wordDiv.style.display = "inline-block";
		// wordDiv.style.margin = "5px";
		// wordDiv.style.backgroundColor = "#f0f0f0";
		// wordDiv.style.cursor = "grab";

		// Drag event
		wordDiv.addEventListener("dragstart", function (e) {
			e.dataTransfer.setData("text/plain", e.target.textContent);
		});

		dragContainer.appendChild(wordDiv);
	});

	// Add drag-and-drop functionality to newly created drop zones
	document.querySelectorAll(".dropZone").forEach(dropZone => {
		dropZone.addEventListener("dragover", (e) => e.preventDefault());
		dropZone.addEventListener("drop", function (e) {
			e.preventDefault();
			dropZone.textContent = e.dataTransfer.getData("text/plain");
		});
	});
}


// Submit radio answers
document.getElementById("radioAnswers").addEventListener("change", function(event) {
	if (event.target.type === "radio") {
		quizSocket.send(JSON.stringify({
			"type": "answerSelection",
			"username": username,
			"question_type": "MCQ",
			"question": qData,
			"selected_option": event.target.value
		}));
	}
});
	
// Submit Drag-and-Drop Answer
document.getElementById("submitDragDropAnswer").addEventListener("click", function () {
	let dropZones = document.querySelectorAll(".dropZone");
	let selectedWords = Array.from(dropZones).map(zone => zone.textContent);
	console.log("Selected words: ", selectedWords);

	quizSocket.send(JSON.stringify({
		"type": "answerSelection",
		"username": username,
		"question_type": "DRAG_DROP",
		"question": qData,
		"selected_option": selectedWords,
	}));
});

//submit written answer
document.getElementById("submitWrittenAnswer").addEventListener("click", function () {
	let writtenAnswer = document.getElementById("writtenAnswer").value;
	quizSocket.send(JSON.stringify({
		"type": "answerSelection",
		"username": username,
		"question_type": "WRITTEN",
		"question": qData,
		"selected_option": writtenAnswer,
	}));
});

