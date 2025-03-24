var correctAnswer = null;
var completeSentence = null;
document.getElementById('quiz-code').textContent = window.opener.hostName;
window.addEventListener("message", function(event) {
	console.log("Received message:", event.data);
	let data = event.data;

	if(typeof data==="string"){
		if(data==="On"){
			document.getElementById('correctAnswerTextMCQ').innerHTML = `<div style="border: 1px solid rgb(255, 255, 255); margin-top: 20px; margin-bottom: 20px; margin-right: 20px; margin-left: 20px; opacity: 0.25;"></div><span style="display: block; font-size: 30px !important; font-weight: 500 !important; color: #ffedd8 !important;">Correct Answer: <br> <span style="font-size: 30px !important; padding-left: 60px !important; font-weight: 500 !important; color: #59ff00 !important;">${correctAnswer}</span></span>`;
			document.getElementById('correctAnswerTextDAD').innerHTML = `<span style="display: block; font-size: 30px !important; font-weight: 500 !important; color: #ffedd8 !important;">Correct Answer: <br><span style="font-size: 30px !important; padding-left: 30px !important; font-weight: 500 !important; color: #59ff00 !important;">${correctAnswer}</span><br>Complete Sentence: <br><span style="font-size: 30px !important; padding-left: 30px !important; font-weight: 500 !important; color: #59ff00 !important;">${completeSentence}</span></span>`;  
			if (window.MathJax) {
				console.log("MathJax:", window.MathJax);

				MathJax.typesetPromise([document.getElementById('correctAnswerTextMCQ')]).then(() => {
					console.log("MathJax re-rendered successfully.");
				}).catch((err) => console.error("MathJax error:", err));

				MathJax.typesetPromise([document.getElementById('correctAnswerTextDAD')]).then(() => {
					console.log("MathJax re-rendered successfully.");
				}).catch((err) => console.error("MathJax error:", err));
			}
		}else{
			document.getElementById('correctAnswerTextMCQ').innerHTML = "";
			document.getElementById('correctAnswerTextDAD').innerHTML = "";
		}
	}else{

		// if (data.type === "studentUpdate") {
		//     const studentLog = document.querySelector('#studentLog');
		//     studentLog.value = data.map.join('\n');
		// }

		const questionElement = document.getElementById('question');
			
		const qData = data.aData;
		

		if (data.type === "qANDa") {
			// data.qData contains the question text.
			// data.aData is the structured question object.
			questionElement.innerHTML = data.qData;
			const qData = data.aData;

			if (data.is_latex || /^\$\$.*\$\$$/.test(data.qData)){
				if (/^\$\$.*\$\$$/.test(data.qData)){
					data.qData = data.qData.slice(2, -2);
				}
				questionElement.innerHTML = `\\( ${data.qData} \\)`;
				questionElement.classList.add("latex");
				if (window.MathJax) {
					console.log("MathJax:", window.MathJax);

					MathJax.typesetPromise([questionElement]).then(() => {
						console.log("MathJax re-rendered successfully.");
					}).catch((err) => console.error("MathJax error:", err));
				}
			}
			
			if (qData.question_type === "MCQ") {
				var correctAnswers = [];

				for (let i = 0; i < data.correctAnswer.length; i++) {
					let index = data.correctAnswer[i] - 1;
					let element;
					
					if (data.aData.latex_answers[index]) {
						element = `\\( ${qData.options[index]} \\)`;
					} else {
						element = qData.options[index];
					}

					correctAnswers.push(element);
				}
				
				console.log("Correct Answers: ", correctAnswers);

                correctAnswer = correctAnswers.join(", ");

				document.getElementById("mcqContainer").style.display = "block";
				document.getElementById("dragDropContainer").style.display = "none";
				document.getElementById("writtenContainer").style.display = "none";
				let radioDiv = document.getElementById('radioAnswers');
				radioDiv.innerHTML = "";

				qData.options.forEach((option, index) => {
					const optionId = `option-${index}`;

					if (data.aData.latex_answers[index]){
						option = `\\( ${option} \\)`;
						radioDiv.innerHTML += `
							<div class="answer-option">
								<div class="answer-container">
									<p class="answer-text" id="latex-option-${index}">${option}</p>
									<div class="bar-container">
										<div class="answer-bar" id="${optionId}-bar"></div>
									</div>
								</div>
								<span id="${optionId}-count">(0)</span>
							</div>
						`;
						const tmp = document.getElementById(`latex-option-${index}`);
						if (window.MathJax) {
							console.log("MathJax:", window.MathJax);

							MathJax.typesetPromise([tmp]).then(() => {
								console.log("MathJax re-rendered successfully.");
							}).catch((err) => console.error("MathJax error:", err));
						}
					} else {
						radioDiv.innerHTML += `
							<div class="answer-option">
								<div class="answer-container">
									<span class="answer-text">${option}</span>
									<div class="bar-container">
										<div class="answer-bar" id="${optionId}-bar"></div>
									</div>
								</div>
								<span id="${optionId}-count">(0)</span>
							</div>
						`;
					}

				});
			}

			// DRAG-AND-DROP QUESTION TYPE (for teacher view)
			else if (qData.question_type === "DRAG_DROP") {
				document.getElementById("mcqContainer").style.display = "none";
				document.getElementById("dragDropContainer").style.display = "block";
				document.getElementById("writtenContainer").style.display = "none";
				
				const tmp = document.getElementById("options");
				tmp.innerHTML = qData.draggable_words.map(word => {
					if (/^\$\$.*\$\$$/.test(word)) {
						return `<span class="latex">${word}</span>`;
					} else {
						return word;
					}
				}).join(", ");
				if (window.MathJax) {
					console.log("MathJax:", window.MathJax);

					MathJax.typesetPromise([tmp]).then(() => {
						console.log("MathJax re-rendered successfully.");
					}).catch((err) => console.error("MathJax error:", err));
				}
				correctAnswer = qData.correct_answer.replace(/ /g, ", ");
				completeSentence = questionElement.innerHTML.replace(/___/g, () => qData.draggable_words.shift());
			}

			else if (qData.question_type === "WRITTEN") {
				document.getElementById("mcqContainer").style.display = "none";
				document.getElementById("dragDropContainer").style.display = "none";
				document.getElementById("writtenContainer").style.display = "block";  
				document.getElementById("writtenQuestionText").innerHTML = qData.text;  
				if (data.is_latex){
					const tmp = document.getElementById("writtenQuestionText")
					tmp.innerHTML = `\\( ${qData.text} \\)`;
					tmp.classList.add("latex");
					if (window.MathJax) {
						console.log("MathJax:", window.MathJax);

						MathJax.typesetPromise([tmp]).then(() => {
							console.log("MathJax re-rendered successfully.");
						}).catch((err) => console.error("MathJax error:", err));
					}
				}
				document.getElementById("writtenAnswerText").textContent = qData.answer;                   
			}

		}
		//UPDATING THE COUNTS FOR MCQ
		else if (data.type === "updateCounts") {
			let student_answers = data.student_answers;
			let totalResponses = data.answer_counts > 0 ? data.answer_counts : 1; 

			let radioDiv = document.getElementById("radioAnswers");
			if (!radioDiv) {
				console.error("MCQ container not found.");
				return;
			}

			let options = Array.from(radioDiv.getElementsByClassName("answer-option"));

			options.forEach((option, index) => {
				const countElement = option.querySelector(`#option-${index}-count`);
				const barElement = option.querySelector(`#option-${index}-bar`);

				let count = student_answers[index] || 0;
				countElement.textContent = `(${count} students)`;

				// Adjust the width of the bar dynamically
				let percentage = (count / totalResponses) * 100;
				barElement.style.width = `${percentage}%`;
			});

			document.getElementById('totalAnswers').textContent = `Total Answers: ${data.answer_counts}`;
		}
		else if (data.type === "updateWrittenAnswers") {
			console.log("Hello");
			const container = document.getElementById("studentResponsesContainer");
		
			let res = data.responses[0];
			console.log("Response: ", res);
	
			// Create a new textbox for each student's response
			let responseBox = document.createElement("textarea");
			responseBox.cols = 100;
			responseBox.rows = 5;
			responseBox.readOnly = true;
			responseBox.value = `Student: ${res.user}\nAnswer: ${res.response}`;
	
			// Optional: Assign a unique ID (useful for tracking)
			responseBox.id = `response-${Date.now()}-${Math.random()}`;
	
			// Add styling
			responseBox.style.marginBottom = "10px";
			responseBox.style.display = "block";
	
			// Append the new textbox to the container without removing previous ones
			container.appendChild(responseBox);
		
		}
		
		
		
	}

	
}); 
