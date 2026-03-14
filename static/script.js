$(document).ready(function(){

const socket = io()

let username=""
let userAvatar=""
let selectedFile=null

const chatWindow=$("#chatWindow")


/* =====================
   EMOJI PANEL
===================== */

$("#emojiBtn").click(function(){

$("#emojiPanel").toggle()

})

$(".emoji").click(function(){

let emoji=$(this).text()

$("#message").val($("#message").val()+emoji)

$("#emojiPanel").hide()

})


/* =====================
   START CHAT
===================== */

$("#startChatBtn").click(function(){

username=$("#startName").val().trim()

if(!username){
alert("Enter your name")
return
}

if(!userAvatar){
alert("Select avatar")
return
}

socket.emit("join",{username:username})

$("#startupModal").hide()

})


/* =====================
   AVATAR SELECT
===================== */

$(".avatarChoice").click(function(){

$(".avatarChoice").removeClass("selected")

$(this).addClass("selected")

userAvatar=$(this).attr("src")

})


/* =====================
   CUSTOM AVATAR
===================== */

$("#customAvatar").change(function(){

let file=this.files[0]

let reader=new FileReader()

reader.onload=e=>{
userAvatar=e.target.result
}

reader.readAsDataURL(file)

})


/* =====================
   SEND MESSAGE
===================== */

function sendMessage(){

let msg=$("#message").val()

if(!msg && !selectedFile) return

if(selectedFile){

let formData=new FormData()
formData.append("file",selectedFile)

fetch("/upload",{method:"POST",body:formData})
.then(res=>res.json())
.then(data=>{

socket.emit("send_message",{
username:username,
avatar:userAvatar,
message:msg,
image:data.url
})

})

}else{

socket.emit("send_message",{
username:username,
avatar:userAvatar,
message:msg
})

}

$("#message").val("")
$("#imagePreview").empty()
selectedFile=null

}

$("#sendBtn").click(sendMessage)


/* =====================
   ENTER SEND
===================== */

$("#message").keydown(function(e){

socket.emit("typing",{username:username})

if(e.key==="Enter" && !e.shiftKey){

e.preventDefault()
sendMessage()

}

})


/* =====================
   RECEIVE MESSAGE
===================== */

socket.on("receive_message",msg=>{
renderMessage(msg)
})


function renderMessage(msg){

let isMe=msg.username===username

let avatar=`<img class="avatar" src="${msg.avatar}">`

chatWindow.append(`

<div class="chat-row ${isMe?"me":"other"}">

${!isMe?avatar:""}

<div class="bubble">

${msg.message||""}

${msg.image?`<img src="${msg.image}" class="chat-img">`:""}

</div>

${isMe?avatar:""}

</div>

`)

chatWindow.scrollTop(chatWindow[0].scrollHeight)

}


/* =====================
   USERS LIST
===================== */

socket.on("users_list",users=>{

$("#userList").empty()

users.forEach(u=>{
$("#userList").append(`<li><span class="onlineDot"></span> ${u}</li>`)
})

})


/* =====================
   IMAGE UPLOAD
===================== */

$("#uploadBtn").click(()=>{
$("#fileInput").click()
})

$("#fileInput").change(function(){

selectedFile=this.files[0]

let reader=new FileReader()

reader.onload=e=>{
$("#imagePreview").html(`<img src="${e.target.result}" class="preview-img">`)
}

reader.readAsDataURL(selectedFile)

})


})