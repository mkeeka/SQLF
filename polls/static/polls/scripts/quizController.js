// Open quiz buttons in a new window
const tempWindow = window.open('/quizButtons/', '_blank');

const hostName = window.hostName;

const environment = window.environment;

var quizSocket = null;
const userType = "teacher";
let allowGuests = true;
var tempData = null;
var currentQuiz = null;
let writtenResponses = {};

function createWebSocket() {
    // Determine WebSocket URL based on environment
    if (environment === 'production') {
        quizSocket = new WebSocket('wss://' + window.location.host + '/ws/polls/' + hostName + '/?type=' + userType);
        localStorage.setItem("socket", quizSocket);
    } else {
        quizSocket = new WebSocket('ws://' + window.location.host + '/ws/polls/' + hostName + '/?type=' + userType);
        localStorage.setItem("socket", quizSocket);
    }
    tempWindow.postMessage(hostName, "*");     
    quizSocket.onopen = function() {
        console.log("WebSocket connected");
    };


    quizSocket.onmessage = function (e) {
        setTimeout(1000);
        const data = JSON.parse(e.data);
        tempData = data;

        tempWindow.postMessage(data, "*");
        
        
        const questionElement = document.getElementById('question');
        
        if (data.type === "qANDa") {
            currentQuiz = data;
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
                document.getElementById("mcqContainer").style.display = "block";
                document.getElementById("dragDropContainer").style.display = "none";
                document.getElementById("writtenContainer").style.display = "none";
                
                let radioDiv = document.getElementById('radioAnswers');
                radioDiv.innerHTML = "";
                qData.options.forEach((option, index) => {
                    
                    if (data.aData.latex_answers[index]){
                        option = `\\( ${option} \\)`;
                        radioDiv.innerHTML += `
                            <p id="latex-option-${index}">
                            ${option} <span id="count${index+1}">(0)</span>
                            </p>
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
                        <p>
                        ${option} <span id="count${index+1}">(0)</span>
                        </p>
                    `;
                    }
                });

				var correctAnswer = [];

				for (let i = 0; i < data.correctAnswer.length; i++) {
					let index = data.correctAnswer[i] - 1;
					let element;
					
					if (data.aData.latex_answers[index]) {
						element = `\\( ${qData.options[index]} \\)`;
					} else {
						element = qData.options[index];
					}

					correctAnswer.push(element);
				}
				
				console.log(correctAnswer);

                var answerText = correctAnswer.join(", ");
                var answerID = document.getElementById('showCorrectAnswer');
					answerID.innerHTML = answerText;
                	answerID.classList.add("latex");
                	if (window.MathJax) {
						console.log("MathJax:", window.MathJax);

						MathJax.typesetPromise([answerID]).then(() => {
							console.log("MathJax re-rendered successfully.");
						}).catch((err) => console.error("MathJax error:", err));
					}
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
                document.getElementById("correctAnswerText").textContent = qData.correct_answer;
            }
            else if (qData.question_type === "WRITTEN") {
                document.getElementById("mcqContainer").style.display = "none";
                document.getElementById("dragDropContainer").style.display = "none";
                document.getElementById("writtenContainer").style.display = "block";  
            
                document.getElementById("writtenQuestionText").innerHTML = qData.text; 
                if (data.is_latex) {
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
            
                // Store responses in the global variable
                writtenResponses = {};
                qData.responses.forEach(response => {
                    writtenResponses[response.user] = response.response;
                });
            
                // Render responses
                renderWrittenResponses();
            }
                      
        }

        else if (data.type === "updateWrittenAnswers") {
            // Update the global var
            for (let i = 0; i < data.responses.length; i++) {
                let response = data.responses[i];
        
                // Ensure the student has an array to store multiple responses
                if (!writtenResponses[response.user]) {
                    writtenResponses[response.user] = [];
                }
        
                
                if (!writtenResponses[response.user].includes(response.response)) {
                    writtenResponses[response.user].push(response.response);
                }
            }
        
            renderWrittenResponses();
        }
        
        
        
        
        //UPDATING THE COUNTS FOR MCQ
        else if (data.type === "updateCounts") {
            // Update the counts next to each answer
            counts = data.answer_counts;
            student_answers = data.student_answers;

            // Loop through each answer option and update the count
            for (let i = 1; i <= 4; i++) {
                const answerCountElement = document.getElementById(`count${i}`);
                if (answerCountElement) {
                    answerCountElement.textContent = `(${student_answers[i-1]} students)`;
                }
            }

            document.getElementById('totalAnswers').textContent = `Total Answers: ${counts}`;
        }
        else if (data.type === "studentUpdate") {
            console.log("student added");
            const studentLog = document.querySelector('#studentLog');
            studentLog.value = data.map.join('\n');
            sendQuizInformation();

            const activeUsers = data.active_users;
            const bannedUsers = data.banned_users;
            const banDropdown = document.getElementById("to_ban");
            const unbanDropdown = document.getElementById("to_unban");
            const bannedUsersTextArea = document.getElementById("BannedUsers");

            // Clear 
            banDropdown.innerHTML = "";
            unbanDropdown.innerHTML = "";
            bannedUsersTextArea.value = ""; 

            // Populate text area for ban
            for (let i = 0; i < bannedUsers.length; i++) {
                bannedUsersTextArea.value += bannedUsers[i] + "\n"; 
            }

            // Populate ban dropdown
            for (let i = 0; i < activeUsers.length; i++) {
                let option = document.createElement("option");
                option.value = activeUsers[i];
                option.textContent = activeUsers[i];
                banDropdown.appendChild(option);
            }

            // Populate unban dropdown
            for (let i = 0; i < bannedUsers.length; i++) {
                let option = document.createElement("option");
                option.value = bannedUsers[i];
                option.textContent = bannedUsers[i];
                unbanDropdown.appendChild(option);
            }
        }
        //TOGGLE GUEST ACCESS
        else if (data.type === "guestStatus") {
            allowGuests = data.allow_guests;
            document.getElementById("guestStatus").innerText = "Guest Access: " + (allowGuests ? "Enabled" : "Disabled");
        }
        //USERNAMES AND HOSTNAME
        else if (data.type === "username") {
            const usernameElement = document.getElementById("username");
            const roomTitleElement = document.getElementById("roomTitle");  
            if (usernameElement) {
                usernameElement.textContent = data.username;
            }
            if (roomTitleElement) {
                if (data.hostName == data.username) {
                    roomTitleElement.textContent = "Quiz Controller, hosted by you"
                } 
                else {
                    roomTitleElement.textContent = "Quiz Controller, hosted by " + data.hostName;
                }
            }
        }
        else {
            console.log("Unknown message type: ", data);
        }
        //tempWindow.postMessage(data, "*");
    };

    quizSocket.onclose = function() {
        console.log("WebSocket connection closed. Reconnecting...");
        setTimeout(createWebSocket, 1000);
    };
}

// Initialize WebSocket connection
createWebSocket();

function sendQuizInformation(){
    console.log("reloaded");
    if (quizSocket.readyState === WebSocket.OPEN) {
        quizSocket.send(JSON.stringify({
            "type": "reloadStudentQuiz",
            "quiz": currentQuiz,
        }));
    }
}


// Event Listeners
document.querySelector('#NextQuestion').onclick = function () {
    let showAnswerStatus = document.getElementById("showAnswerStatus");

    if (showAnswerStatus.textContent === "Showing Answer: On") {
        document.getElementById("showAnswerBtn").click();
    } 
    document.getElementById('radioAnswers').innerHTML = "";
    document.getElementById('totalAnswers').textContent = `Total Answers: 0`;
    if (quizSocket.readyState === WebSocket.OPEN) {
        quizSocket.send(JSON.stringify({
            "type": "nextQuestion",
        }));
    }
};

document.querySelector('#PrevQuestion').onclick = function () {
    let showAnswerStatus = document.getElementById("showAnswerStatus");

    if (showAnswerStatus.textContent === "Showing Answer: On") {
        document.getElementById("showAnswerBtn").click();
    } 
    
    document.getElementById('radioAnswers').innerHTML = "";
    document.getElementById('totalAnswers').textContent = `Total Answers: 0`;
    if (quizSocket.readyState === WebSocket.OPEN) {
        quizSocket.send(JSON.stringify({
            "type": "prevQuestion",
        }));
    }
};

document.querySelector('#RefreshBtn').onclick = function () {
    console.log("refresh");
    console.log(tempData);
    tempWindow.postMessage(tempData, "*");
};

document.querySelector("#toggleGuests").addEventListener("click", function() {
    allowGuests = !allowGuests;
    quizSocket.send(JSON.stringify({
        "type": "toggleGuestAccess",
        "allow_guests": allowGuests
    }));
    document.getElementById("guestStatus").innerText = "Guest Access: " + (allowGuests ? "Enabled" : "Disabled");
});

document.getElementById("showAnswerBtn").addEventListener("click", function () {
    let showAnswerStatus = document.getElementById("showAnswerStatus");

    if (showAnswerStatus.textContent === "Showing Answer: Off") {
        showAnswerStatus.textContent = "Showing Answer: On";
        tempWindow.postMessage("On", "*");
    } 
    else {
        showAnswerStatus.textContent = "Showing Answer: Off";
        tempWindow.postMessage("Off", "*");
    }
    
    quizSocket.send(JSON.stringify({
        'type': 'showCorrectAnswer'
    }));
});

document.getElementById("banUsrBtn").addEventListener("click", function() {
    const userToBan = document.getElementById("to_ban").value;
    if (userToBan && quizSocket.readyState === WebSocket.OPEN) {
        quizSocket.send(JSON.stringify({
            "type": "banUser",
            "username": userToBan
        }));
    }
});

document.getElementById("unbanUsrBtn").addEventListener("click", function() {
    const userToUnban = document.getElementById("to_unban").value;
    if (userToUnban && quizSocket.readyState === WebSocket.OPEN) {
        quizSocket.send(JSON.stringify({
            "type": "unbanUser",
            "username": userToUnban
        }));
    }
});

//Literally just a reloading the student responses
function renderWrittenResponses() {
    let responseContainer = document.getElementById("studentResponses");
    responseContainer.innerHTML = ""; // Clear previous responses

    for (const [student, responses] of Object.entries(writtenResponses)) {
        // Create a wrapper div for each student's responses
        let responseDiv = document.createElement("div");
        responseDiv.className = "student-response";

        // Create a button to toggle response visibility
        let toggleButton = document.createElement("button");
        toggleButton.textContent = student;
        toggleButton.className = "toggle-response";

        // Create a div to hold all responses (starts hidden)
        let responsesContainer = document.createElement("div");
        responsesContainer.style.display = "none";

        // Toggle visibility when button is clicked
        toggleButton.onclick = function () {
            responsesContainer.style.display = responsesContainer.style.display === "none" ? "block" : "none";
        };

        // Create text areas for each response the student has submitted
        responses.forEach(response => {
            let responseTextArea = document.createElement("textarea");
            responseTextArea.value = response;
            responseTextArea.readOnly = true;
            responseTextArea.cols = 100;
            responseTextArea.rows = 5;
            responsesContainer.appendChild(responseTextArea);
            responsesContainer.appendChild(document.createElement("br")); // Add spacing
        });

        // Append elements
        responseDiv.appendChild(toggleButton);
        responseDiv.appendChild(responsesContainer);
        responseContainer.appendChild(responseDiv);
    }
}


