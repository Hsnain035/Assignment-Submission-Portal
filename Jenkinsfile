pipeline {
    agent { label 'fa23-bse-035-linux' }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    triggers {
        githubPush()
    }

    environment {
        IMAGE_NAME = 'assignment-portal'
        IMAGE_TAG = "${BUILD_NUMBER}"
        COMPOSE_PROJECT = 'devopslabmid'
        PUSH_IMAGE = 'true'
        DOCKERHUB_REPO = 'hasnain035/assignment-submission-portal'
    }

    stages {
        stage('Tools Check') {
            steps {
                sh 'docker version && docker compose version'
                sh 'rm -f junit-*.xml'
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .'
            }
        }

        stage('Test with Docker') {
            steps {
                sh '''
                    CID=test-docker-${BUILD_NUMBER}
                    RC=0
                    docker run --name $CID -e DATA_DIR=/tmp/test_data ${IMAGE_NAME}:${IMAGE_TAG} \
                        pytest -v --junitxml=/tmp/junit.xml test_app.py || RC=$?
                    docker cp $CID:/tmp/junit.xml junit-docker.xml || true
                    docker rm -f $CID
                    exit $RC
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    CID=test-compose-${BUILD_NUMBER}
                    RC=0
                    docker compose -p ${COMPOSE_PROJECT} run --name $CID test \
                        pytest -v --junitxml=/tmp/junit.xml test_app.py || RC=$?
                    docker cp $CID:/tmp/junit.xml junit-compose.xml || true
                    docker rm -f $CID
                    exit $RC
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh 'docker compose -p ${COMPOSE_PROJECT} up -d --no-build portal'
            }
        }

        stage('Bonus: Push Image') {
            when { environment name: 'PUSH_IMAGE', value: 'true' }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        SHA=$(git rev-parse HEAD)
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                        docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${DOCKERHUB_REPO}:$SHA
                        docker push ${DOCKERHUB_REPO}:$SHA
                        docker logout
                    '''
                }
            }
        }

        stage('Bonus: Health Check') {
            steps {
                sh '''
                    CID=$(docker compose -p ${COMPOSE_PROJECT} ps -q portal)
                    for i in $(seq 1 30); do
                        STATUS=$(docker inspect -f '{{.State.Health.Status}}' $CID)
                        [ "$STATUS" = healthy ] && break
                        sleep 2
                    done
                    [ "$STATUS" = healthy ] || { echo "Portal is not healthy"; exit 1; }
                    docker exec $CID python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5000/', timeout=5).status)"
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'junit-*.xml'
            sh 'docker rm -f test-docker-${BUILD_NUMBER} test-compose-${BUILD_NUMBER} 2>/dev/null || true'
        }
    }
}
