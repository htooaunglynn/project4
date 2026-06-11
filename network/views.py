from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
import json

from .models import User, Post


def index(request):
    posts_list = Post.objects.all().order_by("-timestamp")
    paginator = Paginator(posts_list, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    
    # We also check if user has liked each post in this page
    # to render the like/unlike icon appropriately
    liked_posts = set()
    if request.user.is_authenticated:
        liked_posts = set(request.user.liked_posts.values_list("id", flat=True))
        
    return render(request, "network/index.html", {
        "page_obj": page_obj,
        "liked_posts": liked_posts
    })


def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "network/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "network/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "network/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "network/register.html")


@login_required
def new_post(request):
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            Post.objects.create(user=request.user, content=content)
    return HttpResponseRedirect(reverse("index"))


def profile_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    posts_list = Post.objects.filter(user=profile_user).order_by("-timestamp")
    
    paginator = Paginator(posts_list, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    
    # Check if logged in user is following profile_user
    is_following = False
    if request.user.is_authenticated and request.user != profile_user:
        is_following = request.user.following.filter(pk=profile_user.pk).exists()
        
    liked_posts = set()
    if request.user.is_authenticated:
        liked_posts = set(request.user.liked_posts.values_list("id", flat=True))
        
    return render(request, "network/profile.html", {
        "profile_user": profile_user,
        "page_obj": page_obj,
        "is_following": is_following,
        "followers_count": profile_user.followers.count(),
        "following_count": profile_user.following.count(),
        "liked_posts": liked_posts
    })


@login_required
def toggle_follow(request, username):
    if request.method == "POST":
        target_user = get_object_or_404(User, username=username)
        if request.user != target_user:
            if request.user.following.filter(pk=target_user.pk).exists():
                request.user.following.remove(target_user)
            else:
                request.user.following.add(target_user)
    return HttpResponseRedirect(reverse("profile", args=[username]))


@login_required
def following_view(request):
    posts_list = Post.objects.filter(user__in=request.user.following.all()).order_by("-timestamp")
    paginator = Paginator(posts_list, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    
    liked_posts = set(request.user.liked_posts.values_list("id", flat=True))
    
    return render(request, "network/following.html", {
        "page_obj": page_obj,
        "liked_posts": liked_posts
    })


@login_required
def edit_post(request, post_id):
    if request.method in ["POST", "PUT"]:
        post = get_object_or_404(Post, pk=post_id)
        if post.user != request.user:
            return JsonResponse({"error": "Unauthorized"}, status=403)
            
        try:
            data = json.loads(request.body)
            content = data.get("content", "").strip()
        except json.JSONDecodeError:
            # Fallback if form-encoded or other format
            content = request.POST.get("content", "").strip()
            
        if not content:
            return JsonResponse({"error": "Content cannot be empty"}, status=400)
            
        post.content = content
        post.save()
        return JsonResponse({"success": True, "content": post.content})
        
    return JsonResponse({"error": "Method not allowed"}, status=405)


@login_required
def toggle_like(request, post_id):
    if request.method in ["POST", "PUT"]:
        post = get_object_or_404(Post, pk=post_id)
        liked = False
        if post.likes.filter(pk=request.user.pk).exists():
            post.likes.remove(request.user)
            liked = False
        else:
            post.likes.add(request.user)
            liked = True
            
        return JsonResponse({
            "liked": liked,
            "likes_count": post.likes.count()
        })
        
    return JsonResponse({"error": "Method not allowed"}, status=405)

