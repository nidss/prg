#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "Actors.generated.h"

class ATown;
class UCameraComponent;
class UMaterialInstanceDynamic;
class UMotion;
class UPointLightComponent;
class USkeletalMeshComponent;

/** Somebody with a body, health and a place on the land. */
UCLASS(Abstract)
class AUnit : public APawn
{
	GENERATED_BODY()
public:
	AUnit();
	void Dress(const FString& Folder, const TArray<FString>& Moves, const TArray<FString>& More, float Scale);
	virtual void Hurt(float Amount, AUnit* By);
	void Turn(const FVector2D& To, float Dt, float Speed = 10);
	void Put(const FVector& At) { SetActorLocation(At); }
	bool Near(const AUnit* O, float Reach) const { return O && FVector::Dist2D(GetActorLocation(), O->GetActorLocation()) < Reach; }
	bool Dead() const { return Health <= 0; }

	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TObjectPtr<UMotion> Motion;
	UPROPERTY() TObjectPtr<ATown> Town;
	float Health = 34, Full = 34, Power = 5, Tall = 110, Since = 9;
	FString Title;

protected:
	void Live(float Dt);
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;
	UPROPERTY() TObjectPtr<AUnit> Aim;
	float Flash = 0, Swing = 0, Blow = 0;
	FVector2D Push = FVector2D::ZeroVector;
};

/** A slime: wanders, chases whoever hits it, bites, melts and comes back. */
UCLASS()
class ASlime : public AUnit
{
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override;
	virtual void Hurt(float Amount, AUnit* By) override;
	FVector Home;
	float Range = 1300;
private:
	FVector Goal = FVector::ZeroVector;
	float Wait = 0, Gone = 0;
	bool bGoing = false;
};

/** Somebody of the town: stands about, takes a few steps, greets the hero. */
UCLASS()
class AFolk : public AUnit
{
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override;
	virtual void Hurt(float Amount, AUnit* By) override {}
	FVector Home = FVector::ZeroVector;
	float Range = 700;
private:
	FVector Goal = FVector::ZeroVector;
	float Wait = 2;
	FVector2D Speedy = FVector2D::ZeroVector;
	bool bGoing = false, bGreeted = false;
};

/** The hero and the eye that follows them. */
UCLASS()
class AHero : public AUnit
{
	GENERATED_BODY()
public:
	AHero();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
	virtual void Hurt(float Amount, AUnit* By) override;
	ASlime* Nearest(float Reach) const;
	void Attack(ASlime* At) { Aim = At; bGoing = false; }
	AUnit* Target() const { return Aim; }

	float Yaw = 0, Pitch = 20, Far = 720;
	bool bAuto = false;
	int32 Kills = 0;
private:
	void Press();
	void Release() { bHeld = false; }
	void Point();
	void Look(float Dt);
	/** Which way to go for a place, round corners. */
	FVector2D Toward(const FVector2D& To, float Dt);
	ASlime* Under(FVector& Ground, bool& bGround) const;
	UPROPERTY() TObjectPtr<UCameraComponent> Eye;
	UPROPERTY() TObjectPtr<UPointLightComponent> Spark;
	FVector Goal = FVector::ZeroVector, Focus = FVector::ZeroVector, Speed = FVector::ZeroVector;
	FVector2D Drag = FVector2D::ZeroVector;
	bool bGoing = false, bHeld = false, bTurning = false, bOther = false;
	TArray<FVector2D> Road;
	FVector2D RoadEnd = FVector2D::ZeroVector;
	float RoadAge = 9, Stuck = 0;
	float Down = 0, Now = 720, Clear = 720, Shake = 0;
};

/** Bars, names and numbers. */
UCLASS()
class ABoard : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
	void Number(const FVector& At, float Amount, bool bMine) { Numbers.Add({ At, Amount, 0, bMine }); }
private:
	struct FNumber { FVector At; float Amount, Age; bool bMine; };
	TArray<FNumber> Numbers;
};

/** Sets the scene. -Shots=folder takes pictures and leaves; -Auto plays by itself. */
UCLASS()
class ARules : public AGameModeBase
{
	GENERATED_BODY()
public:
	ARules();
	virtual void StartPlay() override;
	virtual void Tick(float Dt) override;
	UPROPERTY() TObjectPtr<ATown> Town;
	UPROPERTY() TArray<TObjectPtr<ASlime>> Slimes;
private:
	void Measure();
	FString Shots;
	TArray<FString> Bench;
	int32 Step = -1, Seen = 0;
	double Since = 0, Gpu = 0;
	UPROPERTY() TObjectPtr<AActor> Fixed;
	int32 Shot = 0, Frames = 0;
	float Clock = 0, Next = 14, Slowest = 0;
	double Began = 0;
};
